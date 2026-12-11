"""shared/release_contract.py — 「資料發布時效共同口徑」判定層契約（L0 純規則，零 I/O）。

出處：GPT 2026-12-11「雙案資料發布時效共同口徑」（#1199 c7581270667）；稽核 c7612176310；AI2 派工第一批（f／g／h）。
本檔 **只新增、不改任何既有判定**：既有 `assess_daily`／`assess_monthly`／`compute_cache_staleness` 的預設行為 byte-equal。

三件事（彼此獨立，⛔ 不得互相推導）
-----------------------------------
f 狀態分立 `ReleaseState`：尚未發布／取數失敗／來源隔離／缺資料／未評／無法判定，與 FRESH／STALE 分開。
  ⚠️ 全為**內部碼**；客戶可見字樣一律待 A1 顯示層＋Copy Gate＋GPT 核，本檔不產生任何人話。
g 四量獨立 `FreshnessDimensions`：延遲（交易日）／距今（曆日）／預期發布落差／TTL。
  預期發布落差與 TTL 需「來源參數」（下次應發布日、TTL 日數）；未提供＝None（NV），⛔ 不以預設值或抓取日代入。
h 去重鍵 `DataKey`：資料身分＋觀測日＋版本；版本不同者視為不同紀錄（不可靜默吞掉修訂）。

a／b（第二批）「依下一次應有發布判斷」`assess_release`：**只對已有證據的來源**接發布規則（B1 盤點 #1199 c7612270074：
目前僅 TWSE FMTQIK／MI_5MINS_HIST 兩端點，台北 17:00＝**專案自訂**、官方發布時點 NV）。其餘來源＝未登錄＝一律 UNDETERMINED，
⛔ 不得猜發布時點、不以抓取日補、不把 17:00 套到別的來源。月頻另走 `shared.staleness.monthly_release_status`（due-based，已符合）。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from types import MappingProxyType
from zoneinfo import ZoneInfo
from enum import Enum
from typing import Any, Callable, Iterable

from shared.trading_days import (
    TRADING, UNDETERMINED as _DAY_UNDETERMINED, CalendarSets, classify_day, count_trading_days_after,
    count_weekdays_after)


class ReleaseState(str, Enum):
    """資料取得／發布狀態（內部碼）。與 `FreshnessStatus`（新鮮度）是不同軸。"""

    NOT_YET_PUBLISHED = "not_yet_published"      # 下一期尚未到應發布日（不是過期）
    FETCH_FAILED = "fetch_failed"                # 最近一次取數失敗（來源 cron 自陳）
    SOURCE_QUARANTINED = "source_quarantined"    # 來源被隔離（如 C17 quarantine），不得使用
    MISSING_DATA = "missing_data"                # 無值或無資料日
    NOT_EVALUATED = "not_evaluated"              # 呼叫端明確未評（例如項目尚未接線）
    UNDETERMINED = "undetermined"                # 規則／日期／曆未經證實，無法判定
    RELEASE_DUE = "release_due"                  # 下一期已到期（是否過期交由新鮮度軸判定，本檔不推）


#: 上游抓取狀態字串（對齊 `shared.upstream_state.upstream_state_value` 的輸出）。
_UP_FETCH_FAILED = "FETCH_FAILED"
_UP_NO_NEW_DATA = "NO_NEW_DATA"
_UP_UNDETERMINED = "UNDETERMINED"
#: 嚴格白名單：未知值（含大小寫不符）一律走 UNDETERMINED，⛔ 不靜默落入「已到期／尚未發布」。
_UPSTREAM_ALLOWED = frozenset({"", _UP_NO_NEW_DATA, _UP_FETCH_FAILED, _UP_UNDETERMINED})


def _is_plain_date(d: Any) -> bool:
    return isinstance(d, date) and not isinstance(d, datetime)


def classify_release_state(
    *,
    today: date,
    as_of: date | None,
    has_value: bool,
    next_expected_release: date | None = None,
    upstream_state: str = "",
    source_quarantined: bool = False,
    evaluated: bool = True,
) -> ReleaseState:
    """把證據折成 `ReleaseState`。優先序固定（先擋「不得使用／未評」，再看取數，再看缺值，最後看發布日）：

    1. `evaluated=False` → NOT_EVALUATED
    2. `source_quarantined` → SOURCE_QUARANTINED
    3. `upstream_state == "FETCH_FAILED"` → FETCH_FAILED（只描述最近一次取數；⛔ 不蘊含資料新舊）
    4. 無值或 `as_of` 缺 → MISSING_DATA
    5. `as_of` 型別錯（含 datetime）或晚於 today → UNDETERMINED
    6. `next_expected_release` 未提供／型別錯 → UNDETERMINED（發布時點未證實，⛔ 不以抓取日補）
    7. `today < next_expected_release` → NOT_YET_PUBLISHED；否則 RELEASE_DUE
    上游狀態只接受白名單 {"", NO_NEW_DATA, FETCH_FAILED, UNDETERMINED}：未知值與上游 UNDETERMINED → UNDETERMINED；
    NO_NEW_DATA 不改變本軸（不代表資料最新）。
    """
    if not _is_plain_date(today):
        raise TypeError(f"today 必須是 datetime.date（台北當日）：{today!r}")
    if not evaluated:
        return ReleaseState.NOT_EVALUATED
    if source_quarantined:
        return ReleaseState.SOURCE_QUARANTINED
    if upstream_state not in _UPSTREAM_ALLOWED:
        return ReleaseState.UNDETERMINED
    if upstream_state == _UP_FETCH_FAILED:
        return ReleaseState.FETCH_FAILED
    if upstream_state == _UP_UNDETERMINED:      # 最近一次取數結果未核 → 不下結論（Fail Loud）
        return ReleaseState.UNDETERMINED
    if not has_value or as_of is None:
        return ReleaseState.MISSING_DATA
    if not _is_plain_date(as_of) or as_of > today:
        return ReleaseState.UNDETERMINED
    if not _is_plain_date(next_expected_release):
        return ReleaseState.UNDETERMINED
    return ReleaseState.NOT_YET_PUBLISHED if today < next_expected_release else ReleaseState.RELEASE_DUE


@dataclass(frozen=True)
class FreshnessDimensions:
    """四量各自獨立；任何一量缺來源參數＝None，⛔ 不互相代入、不下結論。"""

    delay_trading_days: int | None            # 延遲：(as_of, today] 交易日數（沿用 assess_daily；判不出＝None）
    age_calendar_days: int | None             # 距今：曆日數（as_of 缺／晚於 today＝None）
    expected_release_gap_days: int | None     # 預期發布落差：today − 下次應發布日（負＝尚未到期、還差幾天；0＝今天到期；正＝已逾；無來源參數＝None）
    ttl_days: int | None                      # TTL：來源參數原樣帶出（未提供＝None）


def freshness_dimensions(
    as_of: date | None,
    *,
    today: date,
    calendar: Any = None,
    calendar_kind: str | None = None,
    next_expected_release: date | None = None,
    ttl_days: int | None = None,
) -> FreshnessDimensions:
    """計算四量。⛔ 不產生 FRESH／STALE 結論（結論仍由既有 `assess_*` 負責）。"""
    if not _is_plain_date(today):
        raise TypeError(f"today 必須是 datetime.date（台北當日）：{today!r}")
    ttl = ttl_days if (isinstance(ttl_days, int) and not isinstance(ttl_days, bool) and ttl_days >= 0) else None
    gap = None
    if _is_plain_date(next_expected_release):
        gap = (today - next_expected_release).days     # 保留負值（比預期早），不夾 0、不吞資訊
    if not _is_plain_date(as_of) or as_of > today:
        return FreshnessDimensions(None, None, gap, ttl)
    age = (today - as_of).days
    delay = None
    if calendar_kind == "weekday":
        delay = count_weekdays_after(as_of, today)
    elif calendar_kind == "twse":
        cnt = count_trading_days_after(as_of, today, calendar)
        if not cnt.unknown_days:        # 日曆未涵蓋／無法分類 → None，⛔ 不填上下界推算值
            delay = cnt.lower
    return FreshnessDimensions(delay, age, gap, ttl)


# ── h 去重鍵 ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DataKey:
    """資料身分＋觀測日＋版本。`version=None`＝來源未標版本（與任何具名版本不同鍵）。"""

    identity: str
    observation_date: date
    version: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identity, str) or not self.identity.strip():
            raise ValueError(f"identity 必須是非空字串：{self.identity!r}")
        if not _is_plain_date(self.observation_date):
            raise TypeError(f"observation_date 必須是 datetime.date：{self.observation_date!r}")
        if self.version is not None and (not isinstance(self.version, str) or not self.version.strip()):
            raise ValueError(f"version 必須是非空字串或 None：{self.version!r}")
        object.__setattr__(self, "identity", self.identity.strip())      # 正規化：'0050' 與 '0050 ' 同鍵
        if self.version is not None:
            object.__setattr__(self, "version", self.version.strip())


def dedupe_by_key(items: Iterable[Any], key_of: Callable[[Any], DataKey]
                  ) -> tuple[list[Any], tuple[tuple[str, date, tuple[str | None, ...]], ...]]:
    """依 `DataKey` 去重（保留第一筆、維持原順序）。同 (identity, observation_date) 出現多個不同版本時
    **全部保留**並於第二回傳值列出（⛔ 不靜默以後者覆蓋前者）。回傳 (kept, conflicts)。"""
    seen: set[DataKey] = set()
    kept: list[Any] = []
    versions: dict[tuple[str, date], list[str | None]] = {}
    for it in items:
        k = key_of(it)
        if not isinstance(k, DataKey):
            raise TypeError(f"key_of 必須回傳 DataKey：{k!r}")
        vs = versions.setdefault((k.identity, k.observation_date), [])
        if k.version not in vs:
            vs.append(k.version)
        if k in seen:
            continue
        seen.add(k)
        kept.append(it)
    conflicts = tuple((i, d, tuple(v)) for (i, d), v in versions.items() if len(v) > 1)
    return kept, conflicts


# ── a／b 下一次應有發布 ─────────────────────────────────────────────────

#: 專案自訂的發布時點（台北時）。⛔ 官方發布時點 NV；兩支 producer 的 `PUBLISH_AFTER_TAIPEI_HOUR` 必須與此相同（測試守住）。
TWSE_PROJECT_PUBLISH_HOUR_TAIPEI: int = 17
_TAIPEI = ZoneInfo("Asia/Taipei")
_SEARCH_BACK_DAYS = 31      # 防無限迴圈，不是業務門檻（對齊 trading_days.NEXT_TRADING_DAY_SEARCH_DAYS）

EVIDENCE_PROJECT_DEFINED = "project_defined"


@dataclass(frozen=True)
class ReleaseRule:
    """已有證據的發布規則。`evidence` 標明證據等級（project_defined＝專案自訂，非官方）。"""

    source_key: str
    publish_hour_taipei: int
    evidence: str = EVIDENCE_PROJECT_DEFINED


#: 只登錄有證據的來源（B1 c7612270074）；新增來源須附證據等級與出處，未登錄＝無法判定。
RELEASE_RULES = MappingProxyType({
    "twse_fmtqik": ReleaseRule("twse_fmtqik", TWSE_PROJECT_PUBLISH_HOUR_TAIPEI),
    "twse_mi_5mins_hist": ReleaseRule("twse_mi_5mins_hist", TWSE_PROJECT_PUBLISH_HOUR_TAIPEI),
})


@dataclass(frozen=True)
class ReleaseAssessment:
    """`state`：NOT_YET_PUBLISHED＝資料已涵蓋「依規則此刻應已發布的最新一期」，下一期尚未到時點（不是過期）；
    RELEASE_DUE（⚠️ 自台北 17:00:00 起成立，16:59:59 為尚未發布）＝依規則已有更新的一期應已發布而 as_of 沒跟上（`missed_releases` 期；是否算過期仍由新鮮度軸另判）；
    UNDETERMINED＝來源未登錄／曆或日期無法證實。⛔ 不產生 FRESH／STALE。"""

    state: ReleaseState
    expected_latest_observation: date | None
    missed_releases: int | None
    next_release_at: datetime | None
    reason: str


def _undet(reason: str) -> ReleaseAssessment:
    return ReleaseAssessment(ReleaseState.UNDETERMINED, None, None, None, reason)


def assess_release(source_key: str, as_of: date | None, *, now: datetime,
                   calendar: CalendarSets | None) -> ReleaseAssessment:
    """依登錄規則判「此刻應已發布的最新觀測日」並與 `as_of` 比較。

    - `now` 必須 tz-aware（換算台北）；naive → TypeError（⛔ 不猜時區）。
    - 規則未登錄／`as_of` 缺或型別錯或晚於「今日」／休市表缺或相關日無法分類 → UNDETERMINED（不跳過未知日）。
    - 預期最新觀測日 E＝由台北今日往回找第一個 `交易日 d` 且 `d 的發布時點 ≤ now`（今日若未過發布時點則不算今日）。
      `as_of > E`（資料日比規則允許的更新）→ UNDETERMINED（規則與資料矛盾，不替任一方下結論）。
    - `missed_releases`＝(as_of, E] 的交易日數（判得出才給）。
    """
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise TypeError(f"now 必須是 tz-aware datetime：{now!r}")
    if not isinstance(source_key, str):
        return _undet(f"source_key 必須是字串：{type(source_key).__name__}")
    rule = RELEASE_RULES.get(source_key)
    if rule is None:
        return _undet(f"來源 {source_key!r} 無已證發布規則（發布時點 NV）")
    if not _is_plain_date(as_of):
        return _undet("資料日缺或型別錯")
    if calendar is None:
        return _undet("休市表取不到")
    tp = now.astimezone(_TAIPEI)
    today = tp.date()
    if as_of > today:
        return _undet(f"資料日 {as_of} 晚於台北今日 {today}")
    cutoff = time(rule.publish_hour_taipei, 0)
    e: date | None = None
    for back in range(_SEARCH_BACK_DAYS):
        d = today - timedelta(days=back)
        v = classify_day(d, closed=calendar.closed, trading=calendar.trading,
                         unclassified=calendar.unclassified, covered_years=calendar.covered_years)
        if v.status == _DAY_UNDETERMINED:
            return _undet(f"找預期最新觀測日時：{v.reason}")
        if v.status != TRADING:
            continue
        if d == today and tp.time() < cutoff:
            continue
        e = d
        break
    if e is None:
        return _undet(f"{today} 往前 {_SEARCH_BACK_DAYS} 天內找不到已到發布時點的交易日")
    if as_of > e:
        return ReleaseAssessment(ReleaseState.UNDETERMINED, e, None, None,
                                 f"資料日 {as_of} 晚於規則下應有的最新觀測日 {e}（規則與資料矛盾）")
    nxt = next_release_after(e, rule, calendar)
    if as_of == e:
        return ReleaseAssessment(ReleaseState.NOT_YET_PUBLISHED, e, 0, nxt, "資料已涵蓋應發布的最新一期")
    cnt = count_trading_days_after(as_of, e, calendar)
    if cnt.unknown_days:
        return ReleaseAssessment(ReleaseState.UNDETERMINED, e, None, nxt, "(as_of, E] 內有無法分類的日子")
    return ReleaseAssessment(ReleaseState.RELEASE_DUE, e, cnt.lower, nxt,
                             f"依規則應已發布至 {e}，資料落後 {cnt.lower} 期")


def next_release_after(observation: date, rule: ReleaseRule, calendar: CalendarSets) -> datetime | None:
    """`observation` 之後下一個交易日的發布時點（台北 tz-aware）；找不到／無法分類 → None。"""
    from shared.trading_days import next_trading_day
    v = next_trading_day(observation, closed=calendar.closed, trading=calendar.trading,
                         unclassified=calendar.unclassified, covered_years=calendar.covered_years)
    if v.status != TRADING:
        return None
    return datetime.combine(v.day, time(rule.publish_hour_taipei, 0), tzinfo=_TAIPEI)


__all__ = ["RELEASE_RULES", "ReleaseRule", "ReleaseAssessment", "assess_release", "next_release_after",
           "TWSE_PROJECT_PUBLISH_HOUR_TAIPEI", "EVIDENCE_PROJECT_DEFINED", "ReleaseState", "classify_release_state", "FreshnessDimensions", "freshness_dimensions",
           "DataKey", "dedupe_by_key"]
