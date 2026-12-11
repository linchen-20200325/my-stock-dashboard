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

不做：a／b（「依下一次應有發布判斷」）— 待 B1 來源清冊（發布週期／曆／時區）後於同一 PR 追加。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any, Callable, Iterable

from shared.freshness_policy import FreshnessStatus, assess_daily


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
    NO_NEW_DATA／UNDETERMINED 的上游狀態不改變本軸（NO_NEW_DATA 不代表資料最新）。
    """
    if not _is_plain_date(today):
        raise TypeError(f"today 必須是 datetime.date（台北當日）：{today!r}")
    if not evaluated:
        return ReleaseState.NOT_EVALUATED
    if source_quarantined:
        return ReleaseState.SOURCE_QUARANTINED
    if upstream_state == _UP_FETCH_FAILED:
        return ReleaseState.FETCH_FAILED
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
    expected_release_gap_days: int | None     # 預期發布落差：today − 下次應發布日（≥0；尚未到期＝0；無來源參數＝None）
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
        gap = max(0, (today - next_expected_release).days)
    if not _is_plain_date(as_of) or as_of > today:
        return FreshnessDimensions(None, None, gap, ttl)
    age = (today - as_of).days
    delay = None
    if calendar_kind in ("twse", "weekday"):
        v = assess_daily(as_of, today=today, calendar=calendar, calendar_kind=calendar_kind)
        if v.status in (FreshnessStatus.FRESH, FreshnessStatus.STALE):
            delay = v.lag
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


__all__ = ["ReleaseState", "classify_release_state", "FreshnessDimensions", "freshness_dimensions",
           "DataKey", "dedupe_by_key"]
