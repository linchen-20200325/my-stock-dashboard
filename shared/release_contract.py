"""shared/release_contract.py — 「資料發布時效共同口徑」判定層契約（L0 純規則，零 I/O）。

出處：GPT 2026-12-11「雙案資料發布時效共同口徑」（#1199 c7581270667，含 12/11 M1–M4 核證）；稽核 c7612176310；
B1 來源盤點 c7612270074。本檔 **只新增、不改任何既有判定**：既有 `assess_daily`／`assess_monthly`／
`compute_cache_staleness` 的預設行為 byte-equal。⚠️ 全為**內部碼／契約**，無任何客戶可見文字（人話待 A1＋Copy Gate）。

單一正式判定（M2）
------------------
`classify_release_state(now=aware instant, next_expected_release_at=aware instant, …)` 是**唯一**正式判定；
`assess_release` 只負責由「已證發布規則＋休市表」導出 `next_expected_release_at` 後呼叫它（兩入口同一路徑，測試對拍）。
- 比較用**評估瞬間**（tz-aware，換算台北），不用日期；日粒度（`date`）輸入**不下日內是否已發布的結論**→ 無法判定。
- 台北 17:00 是**專案自訂取數窗口**（Q36），**不是官方發布證明**（官方發布時點 NV）。窗口之前已取得的已證資料，不得僅因窗口判資料錯；
  資料日比窗口規則更新者＝規則與資料矛盾→無法判定（需核觀測身分與實際可得時點），不判任一方錯。
- 缺規則／休市表／覆蓋期（`covered_years` 上界）→ 無法判定；不跳過無法分類的日子。

兩軸獨立（M4）
--------------
`ReleaseJudgement.source_states`（隔離／取數失敗／未評／取數狀態未核）與 `release`（新鮮度軸：尚未發布／已到期／缺資料／無法判定）
各算各的：已知的隔離、失敗、未評原因全部保留，**不由它們推論資料新舊**；日曆／規則未知只影響 `release`。
`primary` 僅供單一顯示用，優先序：隔離 > 取數失敗 > 未評 > 取數狀態未核 > release。
`NOT_YET_PUBLISHED` 需 `prior_complete is True`（前期齊備已證）才成立；未證→無法判定；`False`→已到期（有歷史缺口，不被「下一期未到」掩蓋）。
無值且尚未到應發布時點→尚未發布（⛔ 不算應有缺值）。

四量獨立（M3，`freshness_dimensions`）：資料日距今（曆日／已核交易日／平日，各自標單位）、發布至取得延遲（時間差）、
應發布缺口（已到期且缺的目標觀測日＋最早欠缺截止時刻）、快取保存期限 TTL（原單位 s／min／d，不強轉、非資料有效期）。

去重（M1）：同鍵（身分＋觀測日＋版本）且規範化內容相同才冪等；同鍵異值→衝突並**隔離，不任選首／末筆**；
不同版本全留存，依 PIT 可得時間選適用版本（`select_version_at`）；未證修訂不自編版本號。
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Hashable, Iterable
from zoneinfo import ZoneInfo

from shared.trading_days import (
    TRADING,
    UNDETERMINED as _DAY_UNDETERMINED,
    CalendarSets,
    classify_day,
    count_trading_days_after,
    count_weekdays_after,
    next_trading_day,
)

_TAIPEI = ZoneInfo("Asia/Taipei")


class ReleaseState(str, Enum):
    """資料取得／發布狀態（內部碼）。與 `FreshnessStatus`（新鮮度）是不同軸。"""

    NOT_YET_PUBLISHED = "not_yet_published"      # 下一期尚未到應發布時點，且前期齊備已證（不是過期）
    FETCH_FAILED = "fetch_failed"                # 最近一次取數失敗（來源 cron 自陳）
    SOURCE_QUARANTINED = "source_quarantined"    # 來源被隔離（如 C17 quarantine），暫停使用
    MISSING_DATA = "missing_data"                # 無值（事實，不宣稱「應有」）；有值但無資料日屬 UNDETERMINED
    NOT_EVALUATED = "not_evaluated"              # 呼叫端明確未評（例如項目尚未接線）
    UNDETERMINED = "undetermined"                # 規則／日期／曆未經證實，無法判定
    RELEASE_DUE = "release_due"                  # 已到預期發布時點而資料未跟上（⛔ 非過期判定；自 17:00:00 起，專案自訂）


_UP_FETCH_FAILED = "FETCH_FAILED"
_UP_NO_NEW_DATA = "NO_NEW_DATA"
_UP_UNDETERMINED = "UNDETERMINED"
#: 嚴格白名單：未知值（含大小寫不符）→ 取數狀態未核（source_states 含 UNDETERMINED）。
_UPSTREAM_ALLOWED = frozenset({"", _UP_NO_NEW_DATA, _UP_FETCH_FAILED, _UP_UNDETERMINED})


def _is_plain_date(d: Any) -> bool:
    return isinstance(d, date) and not isinstance(d, datetime)


def _is_aware(d: Any) -> bool:
    return isinstance(d, datetime) and d.tzinfo is not None and d.tzinfo.utcoffset(d) is not None


def _require_bool(name: str, v: Any) -> None:
    if not isinstance(v, bool):
        raise TypeError(f"{name} 必須是 bool：{type(v).__name__}")


@dataclass(frozen=True)
class ReleaseJudgement:
    """兩軸判定。`source_states`：已知的隔離／取數失敗／未評／取數狀態未核（全保留，順序固定）；
    `release`：發布時效軸；`primary`：單一顯示用代表（優先序見檔頭）。"""

    release: ReleaseState
    source_states: tuple[ReleaseState, ...]
    primary: ReleaseState
    reason: str = ""


def classify_release_state(
    *,
    now: datetime,
    as_of: date | None,
    has_value: bool,
    next_expected_release_at: datetime | date | None = None,
    prior_complete: bool | None = None,
    upstream_state: str = "",
    source_quarantined: bool = False,
    evaluated: bool = True,
) -> ReleaseJudgement:
    """**唯一**正式判定。`now` 與 `next_expected_release_at` 皆須 tz-aware（naive → TypeError）；
    bool 旗標非 bool、`upstream_state` 非字串 → TypeError；`as_of` 型別錯／晚於台北今日 → release＝UNDETERMINED（資料層，不拋）。

    release 軸：
    1. as_of 非 None 且（非 date 或晚於 `now` 的台北日）→ UNDETERMINED
    2. `next_expected_release_at` 為純 date（日粒度）→ UNDETERMINED（不下日內結論）
    3. 無值：`now < next_expected_release_at`（尚未到應發布時點）依 `prior_complete` 三分，狀態與原因一致：
       `True`→NOT_YET_PUBLISHED（「前期齊備已證」；無值不算缺值）；`None`→UNDETERMINED（「前期齊備未證，不下『尚未發布』結論」）；
       `False`→RELEASE_DUE（「前期有已到期缺口」）。已到期（或無 next_expected_release_at）的無值→MISSING_DATA（事實缺值）
    4. 有值但 as_of 缺 → UNDETERMINED（資料日期未核則無法判定；MISSING_DATA 僅指「無值」事實）
    5. `next_expected_release_at` 缺 → UNDETERMINED（發布時點未證實，⛔ 不以抓取日補）
    6. `now < next_expected_release_at` → 前期齊備已證（`prior_complete is True`）才 NOT_YET_PUBLISHED；`None`→UNDETERMINED；`False`→RELEASE_DUE
    7. 否則 RELEASE_DUE
    """
    if not _is_aware(now):
        raise TypeError(f"now 必須是 tz-aware datetime：{type(now).__name__}")
    _require_bool("has_value", has_value)
    _require_bool("source_quarantined", source_quarantined)
    _require_bool("evaluated", evaluated)
    if prior_complete is not None:
        _require_bool("prior_complete", prior_complete)
    if not isinstance(upstream_state, str):
        raise TypeError(f"upstream_state 必須是 str：{type(upstream_state).__name__}")
    nxt = next_expected_release_at
    if nxt is not None and not _is_plain_date(nxt) and not _is_aware(nxt):
        raise TypeError(f"next_expected_release_at 必須是 tz-aware datetime、date 或 None：{type(nxt).__name__}")

    # ── 來源／取數軸（獨立，全保留）
    src: list[ReleaseState] = []
    if source_quarantined:
        src.append(ReleaseState.SOURCE_QUARANTINED)
    if upstream_state == _UP_FETCH_FAILED:
        src.append(ReleaseState.FETCH_FAILED)
    if not evaluated:
        src.append(ReleaseState.NOT_EVALUATED)
    if upstream_state not in _UPSTREAM_ALLOWED or upstream_state == _UP_UNDETERMINED:
        src.append(ReleaseState.UNDETERMINED)

    # ── 發布時效軸（與來源軸互不推論）
    today_tp = now.astimezone(_TAIPEI).date()
    rel, why = _release_axis(now, today_tp, as_of, has_value, nxt, prior_complete)
    primary = src[0] if src else rel
    return ReleaseJudgement(rel, tuple(src), primary, why)


def _release_axis(now: datetime, today_tp: date, as_of: Any, has_value: bool, nxt: Any,
                  prior_complete: bool | None) -> tuple[ReleaseState, str]:
    U = ReleaseState.UNDETERMINED
    if as_of is not None and (not _is_plain_date(as_of) or as_of > today_tp):
        return U, "資料日型別錯或晚於台北今日"
    if _is_plain_date(nxt):
        return U, "應發布時點僅日粒度，不下日內是否已發布的結論"
    not_yet = nxt is not None and now < nxt
    if not has_value:
        if not_yet:
            if prior_complete is True:
                return ReleaseState.NOT_YET_PUBLISHED, "無值且尚未到應發布時點，前期齊備已證"
            if prior_complete is None:
                return U, "無值且前期齊備未證，不下「尚未發布」結論"
            return ReleaseState.RELEASE_DUE, "無值且前期有已到期缺口"
        return ReleaseState.MISSING_DATA, "無值"
    if as_of is None:
        return U, "有值但無資料日"
    if nxt is None:
        return U, "應發布時點未證實（不以抓取日補）"
    if not_yet:
        if prior_complete is True:
            return ReleaseState.NOT_YET_PUBLISHED, "下一期尚未到應發布時點，前期齊備已證"
        if prior_complete is None:
            return U, "前期齊備未證，不下「尚未發布」結論"
        return ReleaseState.RELEASE_DUE, "前期有已到期缺口"
    return ReleaseState.RELEASE_DUE, "已到預期發布時點而資料未跟上"


# ── 已證發布規則（a／b）──────────────────────────────────────────────────

#: 專案自訂的取數窗口（台北時）。⛔ 非官方發布證明；兩支 producer 的 `PUBLISH_AFTER_TAIPEI_HOUR` 必須與此相同（測試守住）。
TWSE_PROJECT_PUBLISH_HOUR_TAIPEI: int = 17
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


def _release_dt(rule: ReleaseRule, d: date) -> datetime:
    return datetime.combine(d, time(rule.publish_hour_taipei, 0), tzinfo=_TAIPEI)


def next_release_after(observation: date, rule: ReleaseRule, calendar: CalendarSets) -> datetime | None:
    """`observation` 之後下一個交易日的取數窗口時點（台北 tz-aware）；找不到／無法分類／超出曆覆蓋 → None。"""
    v = next_trading_day(observation, closed=calendar.closed, trading=calendar.trading,
                         unclassified=calendar.unclassified, covered_years=calendar.covered_years)
    return _release_dt(rule, v.day) if v.status == TRADING else None


def expected_latest_observation(rule: ReleaseRule, now: datetime, calendar: CalendarSets
                                ) -> tuple[date | None, str]:
    """此刻依規則應已到取數窗口的最新交易日 E；判不出（無法分類／曆未涵蓋／找不到）→ (None, 原因)。"""
    tp = now.astimezone(_TAIPEI)
    today = tp.date()
    cutoff = time(rule.publish_hour_taipei, 0)
    for back in range(_SEARCH_BACK_DAYS):
        d = today - timedelta(days=back)
        v = classify_day(d, closed=calendar.closed, trading=calendar.trading,
                         unclassified=calendar.unclassified, covered_years=calendar.covered_years)
        if v.status == _DAY_UNDETERMINED:
            return None, f"找預期最新觀測日時：{v.reason}"
        if v.status != TRADING:
            continue
        if d == today and tp.time() < cutoff:
            continue
        return d, ""
    return None, f"{today} 往前 {_SEARCH_BACK_DAYS} 天內找不到已到取數窗口的交易日"


def missing_target_dates(as_of: date, e: date, calendar: CalendarSets) -> tuple[date, ...] | None:
    """(as_of, e] 內的交易日（＝已到期而資料沒有的目標觀測日）；任一日無法分類 → None（不給）。"""
    out: list[date] = []
    d = as_of
    while d < e:
        d = d + timedelta(days=1)
        v = classify_day(d, closed=calendar.closed, trading=calendar.trading,
                         unclassified=calendar.unclassified, covered_years=calendar.covered_years)
        if v.status == _DAY_UNDETERMINED:
            return None
        if v.status == TRADING:
            out.append(d)
    return tuple(out)


@dataclass(frozen=True)
class ReleaseAssessment:
    """`judgement`＝唯一正式判定結果；`state`＝其發布時效軸；⛔ 不產生 FRESH／STALE。
    `missing_observation_dates`＝已到期而資料沒有的目標觀測日（判得出才給；None＝無法判定）。"""

    judgement: ReleaseJudgement
    expected_latest_observation: date | None
    missing_observation_dates: tuple[date, ...] | None
    next_release_at: datetime | None
    reason: str

    @property
    def state(self) -> ReleaseState:
        return self.judgement.release

    @property
    def missed_releases(self) -> int | None:
        return None if self.missing_observation_dates is None else len(self.missing_observation_dates)


def assess_release(source_key: str, as_of: date | None, *, now: datetime,
                   calendar: CalendarSets | None, has_value: bool = True,
                   prior_complete: bool | None = True, upstream_state: str = "",
                   source_quarantined: bool = False, evaluated: bool = True) -> ReleaseAssessment:
    """由已證規則＋休市表導出 `next_expected_release_at`（＝`as_of` 之後下一個交易日的 17:00 取數窗口），
    再交給 `classify_release_state`（單一路徑）。`prior_complete` 預設 True 僅代表「呼叫端只問最新一期」；
    歷史缺口請傳實證值。規則未登錄／`as_of` 缺或型別錯／休市表缺／超出曆覆蓋 → 發布時效軸 UNDETERMINED。
    `as_of` 晚於規則下應有的最新觀測日 → 矛盾→UNDETERMINED（窗口非官方證明，不判資料錯）。"""
    if not _is_aware(now):
        raise TypeError(f"now 必須是 tz-aware datetime：{type(now).__name__}")
    rule = RELEASE_RULES.get(source_key) if isinstance(source_key, str) else None
    kw = dict(upstream_state=upstream_state, source_quarantined=source_quarantined, evaluated=evaluated,
              prior_complete=prior_complete)
    U = ReleaseState.UNDETERMINED

    def mk(override: str | None, nxt, e=None, miss=None) -> ReleaseAssessment:
        j = classify_release_state(now=now, as_of=as_of, has_value=has_value,
                                   next_expected_release_at=nxt, **kw)
        if override is not None:   # 規則／曆層無法證實：只覆寫發布時效軸，來源軸照舊保留
            j = ReleaseJudgement(U, j.source_states, j.source_states[0] if j.source_states else U, override)
        return ReleaseAssessment(j, e, miss, nxt, j.reason)

    def und(why: str, e=None) -> ReleaseAssessment:
        # 「無值」是事實，與規則／曆是否已證無關 → 仍交給 classify（MISSING_DATA）；有值才因規則／曆未證而無法判定
        return mk(why if has_value else None, None, e)

    if rule is None:
        return und("來源無已證發布規則（發布時點 NV）")
    if not _is_plain_date(as_of):
        return mk(None, None)                      # classify 依 as_of 缺／型別錯判（MISSING_DATA／UNDETERMINED）
    if calendar is None:
        return und("休市表取不到")
    e, why = expected_latest_observation(rule, now, calendar)
    if e is None:
        return und(why)
    nxt = next_release_after(as_of, rule, calendar)
    if nxt is None:
        return und("下一個應發布時點無法由休市表證實（無法分類或超出曆覆蓋）", e)
    if as_of > e:
        return mk(f"資料日 {as_of} 晚於規則下應有的最新觀測日 {e}；17:00 為專案自訂窗口非官方證明，需核觀測身分與實際可得時點",
                  nxt, e)
    return mk(None, nxt, e, missing_target_dates(as_of, e, calendar))


# ── M3 四量獨立 ─────────────────────────────────────────────────────────

TTL_UNITS = ("s", "min", "d")


@dataclass(frozen=True)
class Ttl:
    """快取保存期限（原單位，不強轉）。⛔ 這是快取保存期限，不是資料有效期。"""

    value: int
    unit: str


@dataclass(frozen=True)
class ReleaseGap:
    """應發布缺口：已到期而資料沒有的目標觀測日，與最早欠缺的截止時刻（`missing` 空＝判得出且無缺口）。"""

    missing: tuple[date, ...]
    earliest_deadline: datetime | None


@dataclass(frozen=True)
class FreshnessDimensions:
    """四量各自獨立；缺來源參數／無法證實＝None，⛔ 不互相代入、不推算冒充。"""

    age_calendar_days: int | None             # 資料日距今：曆日
    age_trading_days: int | None              # 資料日距今：已核交易日（僅 calendar_kind='twse' 且休市表可判；否則 None）
    age_weekdays: int | None                  # 資料日距今：平日數（calendar_kind='weekday'；⛔ 不是交易日）
    acquisition_delay: timedelta | None       # 發布至取得延遲（兩個 aware 時刻之差；取得早於發布→None）
    release_gap: ReleaseGap | None            # 應發布缺口（None＝無法判定；有物件＝判得出）
    ttl: Ttl | None                           # 快取保存期限（原單位；非法→None）


def freshness_dimensions(
    as_of: date | None,
    *,
    now: datetime,
    calendar: CalendarSets | None = None,
    calendar_kind: str | None = None,
    source_key: str | None = None,
    published_at: datetime | None = None,
    acquired_at: datetime | None = None,
    ttl_value: int | None = None,
    ttl_unit: str | None = None,
) -> FreshnessDimensions:
    """計算四量。⛔ 不產生 FRESH／STALE 結論。`now` 須 tz-aware（距今以台北日計）。"""
    if not _is_aware(now):
        raise TypeError(f"now 必須是 tz-aware datetime：{type(now).__name__}")
    today = now.astimezone(_TAIPEI).date()
    # 發布至取得延遲
    delay = None
    if _is_aware(published_at) and _is_aware(acquired_at) and acquired_at >= published_at:
        delay = acquired_at - published_at
    # TTL
    ttl = None
    if (isinstance(ttl_value, int) and not isinstance(ttl_value, bool) and ttl_value >= 0
            and ttl_unit in TTL_UNITS):
        ttl = Ttl(ttl_value, ttl_unit)
    ok_asof = _is_plain_date(as_of) and as_of <= today
    age_c = age_t = age_w = None
    if ok_asof:
        age_c = (today - as_of).days
        if calendar_kind == "weekday":
            age_w = count_weekdays_after(as_of, today)
        elif calendar_kind == "twse" and calendar is not None:
            cnt = count_trading_days_after(as_of, today, calendar)
            if not cnt.unknown_days:
                age_t = cnt.lower
    # 應發布缺口：需已證規則＋休市表＋資料日
    gap = None
    rule = RELEASE_RULES.get(source_key) if isinstance(source_key, str) else None
    if rule is not None and calendar is not None and ok_asof:
        e, _ = expected_latest_observation(rule, now, calendar)
        if e is not None and as_of <= e:
            miss = missing_target_dates(as_of, e, calendar)
            if miss is not None:
                gap = ReleaseGap(miss, _release_dt(rule, miss[0]) if miss else None)
    return FreshnessDimensions(age_c, age_t, age_w, delay, gap, ttl)


# ── M1 去重／版本 ───────────────────────────────────────────────────────

@dataclass(frozen=True)
class DataKey:
    """資料身分＋觀測日＋版本。`version=None`＝來源未標版本（與任何具名版本不同鍵；⛔ 不自編版本號）。"""

    identity: str
    observation_date: date
    version: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.identity, str) or not self.identity.strip():
            raise ValueError(f"identity 必須是非空字串：{type(self.identity).__name__}")
        if not _is_plain_date(self.observation_date):
            raise TypeError(f"observation_date 必須是 datetime.date：{type(self.observation_date).__name__}")
        if self.version is not None and (not isinstance(self.version, str) or not self.version.strip()):
            raise ValueError(f"version 必須是非空字串或 None：{type(self.version).__name__}")
        object.__setattr__(self, "identity", self.identity.strip())
        if self.version is not None:
            object.__setattr__(self, "version", self.version.strip())


@dataclass(frozen=True)
class DedupeResult:
    """`kept`：冪等去重後保留（同鍵同內容留第一筆；不同版本全留）；
    `conflicts`：同鍵異值的 (key, 全部衝突項)——這些項**不在 kept**（隔離，不任選首／末筆）；
    `duplicates_dropped`：冪等重複被丟的筆數。

    ⚠️ `conflicts` 內為呼叫端傳入的**原物件**（可能含持倉／自選等私人值）：呼叫端不得整包
    log／print／序列化；只可記筆數與 `DataKey` 以外的非私欄位。本模組不 log、不 print。"""

    kept: tuple[Any, ...]
    conflicts: tuple[tuple[DataKey, tuple[Any, ...]], ...]
    duplicates_dropped: int


def dedupe_by_key(items: Iterable[Any], key_of: Callable[[Any], DataKey],
                  content_of: Callable[[Any], Hashable]) -> DedupeResult:
    """依 `DataKey` 去重。`content_of` 必須回傳**已規範化**的可雜湊內容（呼叫端負責規範化；用於冪等判定）。
    同鍵同內容＝冪等（留第一筆）；同鍵異內容＝衝突，該鍵全部項隔離；不同版本＝不同鍵，全留。"""
    groups: dict[DataKey, list[tuple[int, Any, Hashable]]] = {}
    for i, it in enumerate(items):
        k = key_of(it)
        if not isinstance(k, DataKey):
            raise TypeError(f"key_of 必須回傳 DataKey：{type(k).__name__}")
        c = content_of(it)
        try:
            hash(c)
        except TypeError:
            raise ValueError(f"content_of 必須回傳已規範化的可雜湊內容（得到 {type(c).__name__}）") from None
        groups.setdefault(k, []).append((i, it, c))
    kept: list[tuple[int, Any]] = []
    conflicts: list[tuple[DataKey, tuple[Any, ...]]] = []
    dropped = 0
    for k, rows in groups.items():
        if len({c for _, _, c in rows}) == 1:
            kept.append((rows[0][0], rows[0][1]))
            dropped += len(rows) - 1
        else:
            conflicts.append((k, tuple(it for _, it, _ in rows)))
    kept.sort(key=lambda t: t[0])
    return DedupeResult(tuple(it for _, it in kept), tuple(conflicts), dropped)


@dataclass(frozen=True)
class VersionSelection:
    """`selected`＝依 PIT 可得時間選出的適用項；None＝無法選（`reason` 說明）。"""

    selected: Any
    reason: str


def select_version_at(group: Iterable[Any], *, key_of: Callable[[Any], DataKey],
                      available_at_of: Callable[[Any], datetime | None],
                      evaluated_at: datetime) -> VersionSelection:
    """同 (身分, 觀測日) 的已證不同版本，依 PIT 選出「評估瞬間已可得」中可得時間最晚者。
    - 僅考慮具名版本且 `available_at` 為 aware 者；`available_at > evaluated_at` 者不可用（不倒填）。
    - 群內有版本 None 或缺可得時間而同群還有其他項 → 無法判定（未證修訂不編號、不猜先後）。
    - 最晚可得時間並列但版本不同 → 無法判定。單一項時：須 aware 且 ≤ 評估瞬間才可選。"""
    if not _is_aware(evaluated_at):
        raise TypeError(f"evaluated_at 必須是 tz-aware datetime：{type(evaluated_at).__name__}")
    rows = list(group)
    if not rows:
        return VersionSelection(None, "群組為空")
    keys = {(key_of(r).identity, key_of(r).observation_date) for r in rows}
    if len(keys) != 1:
        return VersionSelection(None, "群組含不同身分／觀測日")
    infos = [(r, key_of(r).version, available_at_of(r)) for r in rows]
    if len(infos) > 1 and any(v is None or not _is_aware(a) for _, v, a in infos):
        return VersionSelection(None, "多項並存而有項目缺版本或可得時間（未證修訂，不猜先後）")
    avail = [(r, v, a) for r, v, a in infos if _is_aware(a) and a <= evaluated_at]
    if not avail:
        return VersionSelection(None, "評估瞬間尚無可得版本（不倒填）")
    top = max(a for _, _, a in avail)
    tops = [(r, v) for r, v, a in avail if a == top]
    if len({v for _, v in tops}) != 1:
        return VersionSelection(None, "最晚可得時間並列但版本不同")
    return VersionSelection(tops[0][0], "")


__all__ = [
    "ReleaseState", "ReleaseJudgement", "classify_release_state",
    "RELEASE_RULES", "ReleaseRule", "ReleaseAssessment", "assess_release", "next_release_after",
    "expected_latest_observation", "missing_target_dates",
    "TWSE_PROJECT_PUBLISH_HOUR_TAIPEI", "EVIDENCE_PROJECT_DEFINED",
    "Ttl", "TTL_UNITS", "ReleaseGap", "FreshnessDimensions", "freshness_dimensions",
    "DataKey", "DedupeResult", "dedupe_by_key", "VersionSelection", "select_version_at",
]


# ══════════════════════════════════════════════════════════════════════
# 月頻「到期日當天」判定(GPT M2;P1 audit G-E)—— additive,不改 shared.staleness 既有行為
# ══════════════════════════════════════════════════════════════════════
def monthly_release_with_due_day(
    as_of,
    *,
    indicator: str | None = None,
    lag_days: int | None = None,
    today: date,
) -> tuple[int | None, int | None, ReleaseState | None]:
    """`shared.staleness.monthly_release_status` 的加註版:回 `(periods_behind, overdue_days, due_day_state)`。

    前兩項**逐字等於** `monthly_release_status`(不改既有行為、不改既有 consumer)。
    `due_day_state`:今天正是「某期的原定發布日」(零緩衝、該期剛轉為應發布)時為 `ReleaseState.UNDETERMINED`
    ——日粒度只知日期,無法判定當日內是否已發布(M2:日粒度不下日內結論;不是「落後 0 期」的保證)。
    資料已含該期(as_of ≥ 該期)→ None。其他情況為 None(= 無加註)。as_of／序列未登錄 → (None, None, None)。
    """
    from shared import staleness as _st

    if not isinstance(today, date) or isinstance(today, datetime):
        raise TypeError(f"today 必須是 datetime.date：{type(today).__name__}")
    behind, overdue = _st.monthly_release_status(
        as_of, indicator=indicator, lag_days=lag_days, today=today)
    if behind is None:
        return (None, None, None)
    lag = _st._resolve_monthly_lag(indicator, lag_days)
    if lag is None:
        return (behind, overdue, None)
    strict_exp = _st.expected_latest_data_month(lag_days=lag, today=today, grace_days=0)
    # 零緩衝「應已發布」的最新期之原定發布日 == 今天 → 正是到期日當天
    asof_d = _st._extract_latest_date(as_of, date_col="date")
    missing_due_period = (asof_d is not None
                          and _st._month_index(_st._month_start(asof_d)) < _st._month_index(strict_exp))
    due_today = (missing_due_period
                 and _st.monthly_publication_due(strict_exp, lag_days=lag) == today)
    return (behind, overdue, ReleaseState.UNDETERMINED if due_today else None)
