"""src/services/ui2/four_axis_vm.py — 「🗂 資料與設定」四軸狀態 View Model（L3 純函式；B-FOURAXIS-VM-S1）。

輸入：`FourAxisStatusPayload.to_plain_dict()` 的輸出（JSON-clean dict；亦接受
`FourAxisStatusSupply.to_plain_dict()` 的 `{"payload": ..., "provenance_gaps": [...]}` 外層）。
輸出：`FourAxisVM`（frozen dataclass）。四軸固定順序 ①②③④、**並列、不合成**（無總分／總燈／加權）。

硬界（寫死）：
- 只 import 標準庫與 `shared.*`；⛔ src.compute／src.data／streamlit／時鐘（G2 守衛 + 測試 AST 自檢）。
- 輸入一律以 dict 鍵讀取；缺鍵／型別不符／空容器 ⇒ 該軸 fail closed 為「無法判定」＋原因碼，
  ⛔ raise 到呼叫端、⛔ 補 0。
- 狀態只用 DEC-124 既有五態（`FieldState`）＋ `JudgementState.UNDETERMINABLE`；⛔ 第 6 態。
- missing ≠ 0：None 的計數一律顯示 `TEXT_RISK_CAP_UNDETERMINABLE`（⬜ 無法判定），數值 0 才顯示「0」；
  bool 不當 int。
- ② 恆 fail-closed（權利未核）：任何位置 ⛔「正確」「通過」類字樣，且 scope 須帶出。
- ③ 僅 DEC-029 原射程（scope=daily_trading_day_only）；④ 僅 segment_valued_ratio_only。
- 文案：既有字樣一律取自 `shared.ui2_contract.text`；原因碼／標籤的白話對照在 `REASON_TEXT`／`LABEL_TEXT`，
  **全部為 draft（待 GPT／客戶定稿，UI render 前不得上線）**。
"""
from __future__ import annotations

from dataclasses import dataclass, fields, is_dataclass
from enum import Enum
from typing import Any

from shared.ui2_contract.models import FieldState, JudgementState
from shared.ui2_contract.text import (
    ALLOWED_STATUS_PREFIXES, TEXT_ASOF_MISSING, TEXT_MISSING_NOT_FETCHED, TEXT_NOT_EVALUATED,
    TEXT_RISK_CAP_UNDETERMINABLE, TEXT_UNAVAILABLE,
)

# ── 軸識別／scope（字串機器碼；與 compute 端常數由測試對照，本檔不 import compute）──────────────
AXIS_ACQUISITION = "acquisition"
AXIS_CORRECTNESS = "correctness"
AXIS_FRESHNESS = "freshness"
AXIS_ONEBRAIN = "onebrain_completeness"
#: 固定順序 ①②③④（⛔ 重排、⛔ 增減）。
AXIS_ORDER: tuple = (AXIS_ACQUISITION, AXIS_CORRECTNESS, AXIS_FRESHNESS, AXIS_ONEBRAIN)
SCOPE_STRUCTURAL_ONLY = "structural_only"
SCOPE_DAILY_TRADING_DAY_ONLY = "daily_trading_day_only"
SCOPE_SEGMENT_VALUED_RATIO_ONLY = "segment_valued_ratio_only"
_EXPECTED_SCOPE: dict = {
    AXIS_CORRECTNESS: SCOPE_STRUCTURAL_ONLY,
    AXIS_FRESHNESS: SCOPE_DAILY_TRADING_DAY_ONLY,
    AXIS_ONEBRAIN: SCOPE_SEGMENT_VALUED_RATIO_ONLY,
}

# ── VM 自有原因碼（輸入結構不合時 fail closed 用；非資料語意態）──────────────────────────────
VM_REASON_PAYLOAD_INVALID = "payload_invalid"
VM_REASON_AXIS_MISSING = "axis_missing"
VM_REASON_AXIS_INVALID = "axis_invalid"
VM_REASON_JUDGEMENT_INVALID = "judgement_invalid"
VM_REASON_REASONS_MISSING = "reasons_missing"
VM_REASON_COUNTS_MISSING = "counts_missing"
VM_REASON_ITEM_INVALID = "item_invalid"
VM_REASON_SCOPE_UNEXPECTED = "scope_unexpected"
VM_REASON_AXIS_AGGREGATE_RULE_UNDEFINED = "axis_aggregate_rule_undefined"   # ①③④ 軸級聚合口徑未決
VM_REASON_FRESHNESS_POLICY_UNBOUND = "freshness_policy_unbound"   # ③ 逐項無「已核新鮮度 policy」綁定 ⇒ 不判符合時效／過期（S3 c7581270667；BL:225）

# ══════════════════════════════════════════════════════════════════════
# 文案：全部 draft（待 GPT／客戶定稿；UI render 前不得上線）
# ══════════════════════════════════════════════════════════════════════
REASON_TEXT_DRAFT = True


@dataclass(frozen=True)
class DraftText:
    """白話對照單項。`draft=True`＝未經客戶／GPT 定稿，⛔ 直接上線。"""
    text: str
    draft: bool = True


def _d(text: str) -> DraftText:
    return DraftText(text=text, draft=True)


#: 原因碼 → 白話（draft）。涵蓋 compute 端全部 REASON_*／UNIV_REASON_*／PROBLEM_*／SVC_REASON_*／GAP_*
#: 與 VM 自有碼（完整性由測試對照 compute 常數強制）。②相關字句 ⛔「正確」「通過」。
REASON_TEXT: dict = {
    "threshold_not_decided": _d("門檻尚未核定"),
    "no_denominators": _d("尚未定義應取得的資料項目"),
    "invalid_denominator_object": _d("應取得項目資料格式不符"),
    "invalid_source_id": _d("來源代號格式不符"),
    "duplicate_source_id": _d("來源代號重複"),
    "denominator_missing": _d("應取得項目數尚未確定，無法計算比例"),   # ① 情境（expected_count=None）；④ 零分母見 _CONTEXT_REASON_TEXT
    "denominator_zero": _d("應取得項目數為0，無法計算比例"),
    "denominator_invalid": _d("應取得項目數格式不符"),
    "acquired_missing": _d("已取得項目數未知"),
    "acquired_invalid": _d("已取得項目數格式不符"),
    "acquired_exceeds_denominator": _d("已取得項目數超過應取得項目數"),
    "acquired_container_invalid": _d("已取得項目資料格式不符"),
    "digest_coverage_missing": _d("分析覆蓋紀錄缺漏"),
    "digest_coverage_invalid": _d("分析覆蓋資料格式不符"),
    "segments_incomplete": _d("分段資料不齊"),
    "segment_invalid": _d("分段資料自相矛盾或格式不符"),
    "records_missing": _d("沒有逐筆紀錄"),
    "field_missing": _d("必要欄位缺漏"),
    "rights_unverified": _d("權利尚未核定，不放行"),
    "value_not_finite": _d("數值無效（非有限數）"),
    "frequency_out_of_scope": _d("非日頻資料，不在本次檢查範圍"),
    "as_of_missing": _d("缺資料日"),
    "calendar_unavailable": _d("交易日曆不可用"),
    "lag_unknown_calendar": _d("休市表有缺口，落後天數不明"),
    "as_of_invalid": _d("資料日格式不符或晚於評估日"),
    "ratio_out_of_range": _d("比例超出合理範圍"),
    "registry_missing": _d("登記清單缺漏"),
    "inventory_missing": _d("盤點清單缺漏"),
    "duplicate_row_id": _d("盤點列代號重複"),
    "r2_inventory_unreadable": _d("盤點檔無法讀取"),
    "r2_section_missing": _d("盤點檔缺少必要章節"),
    "r2_row_malformed": _d("盤點列格式不符"),
    "r2_declared_totals_missing": _d("盤點檔未記載總數"),
    "r2_row_count_mismatch": _d("盤點列數與記載總數不符"),
    "r2_row_ids_mismatch": _d("盤點列代號與記載清單不符"),
    "registry_count_mismatch": _d("登記數與盤點記載總數不符"),
    "as_of_not_provided": _d("呼叫端未提供資料日"),
    "measured_commit_not_provided": _d("呼叫端未提供量測版本"),
    "used_not_bool": _d("段落使用標記格式不符"),
    "used_with_withheld_reason": _d("段落同時標示使用與拒用"),
    "withheld_reason_missing": _d("缺少未採用原因"),
    "withheld_reason_invalid": _d("未採用原因無法辨識"),
    # 段落拒用原因（WITHHELD_REASONS）
    "no_stamp": _d("缺資料戳記"),
    "stale": _d("資料過期"),
    "fetch_failed": _d("取得失敗"),
    "undetermined": _d("無法判定"),
    "pit_violation": _d("資料不符合時點規則"),
    "not_loaded": _d("尚未載入"),
    "partial": _d("僅部分取得"),
    # VM 自有碼
    VM_REASON_PAYLOAD_INVALID: _d("四軸資料結構不符，無法讀取"),
    VM_REASON_AXIS_MISSING: _d("缺少此軸資料"),
    VM_REASON_AXIS_INVALID: _d("此軸資料結構不符"),
    VM_REASON_JUDGEMENT_INVALID: _d("判定欄位缺漏或格式不符"),
    VM_REASON_REASONS_MISSING: _d("無法判定但未附原因"),
    VM_REASON_COUNTS_MISSING: _d("計數缺漏或格式不符"),
    VM_REASON_ITEM_INVALID: _d("明細列格式不符"),
    VM_REASON_SCOPE_UNEXPECTED: _d("檢查範圍缺漏或不符"),
    VM_REASON_AXIS_AGGREGATE_RULE_UNDEFINED: _d("整體判定規則尚未核定，僅顯示各項狀態"),
    VM_REASON_FRESHNESS_POLICY_UNBOUND: _d("尚無已核准的新鮮度門檻"),     # S3：GPT 直接回答；正式 Copy 待本人 Gate
}

#: 同碼分情境的已核字樣（片B-2；本人核准 c7543625800）。鍵＝(原因碼, 情境)；canonical 碼不變，僅選字。
CTX_ZERO_DENOMINATOR = "zero_denominator"      # ④ OneBrain 0／0：分母為 0（VM 自行附加 denominator_missing 的情境）
_CONTEXT_REASON_TEXT: dict = {
    ("denominator_missing", CTX_ZERO_DENOMINATOR): _d("沒有可計算的分母"),
}

#: 軸標題／欄位標籤／scope 說明（draft）。②標題 ⛔ 含「正確」。
LABEL_TEXT: dict = {
    AXIS_ACQUISITION: _d("取得完整度"),
    AXIS_CORRECTNESS: _d("結構檢查"),     # S3：GPT 直接回答（c7581270667 17:23Z）；權利另以 rights_unverified 獨立揭露（拒收保留）。正式 Copy 待本人 Gate
    AXIS_FRESHNESS: _d("新鮮度（日頻）"),
    AXIS_ONEBRAIN: _d("OneBrain 分析完整度"),
    "denominator_count": _d("應取得項目數"),
    "acquired_count": _d("已取得"),
    "missing_count": _d("缺漏數"),
    "complete_count": _d("已判"),
    "incomplete_count": _d("判不出"),
    "out_of_scope_count": _d("範圍外"),
    "fresh_count": _d("符合時效"),
    "stale_count": _d("過期"),
    "valued_segment_count": _d("已採用的分析段數"),
    "segment_count": _d("總段數"),
    "lag": _d("延遲"),
    "valued": _d("段落是否採用"),
    SCOPE_STRUCTURAL_ONLY: _d("僅核欄位與數值結構，尚未核對內容"),     # S3：GPT 直接回答；正式 Copy 待本人 Gate
    SCOPE_DAILY_TRADING_DAY_ONLY: _d("僅日頻交易日"),
    SCOPE_SEGMENT_VALUED_RATIO_ONLY: _d("僅計段落採用比例（非分析完整度）"),
}

#: 同鍵分軸標籤（片B-2；L8／L9 ②③ 語意不同）。鍵＝(軸, 計數鍵)；CountVM.key 不變。
#: 未帶軸（或不在表內）退回 LABEL_TEXT 現字（行為同今日）；②③ 生產路徑皆帶軸，由測試證明不走退路。
_AXIS_LABEL_TEXT: dict = {
    (AXIS_CORRECTNESS, "complete_count"): _d("結構檢查完整筆數"),
    (AXIS_CORRECTNESS, "incomplete_count"): _d("結構檢查未完整筆數"),
    (AXIS_FRESHNESS, "complete_count"): _d("已判定新鮮度筆數"),
    (AXIS_FRESHNESS, "incomplete_count"): _d("新鮮度無法判定筆數"),
}

#: 已核且正確的 lag 單位顯示字（機器碼 → 字）。**現為空**：「交易日／平日」未經核准，不得當正式字樣。
#: 不在表內的單位（含 trading_day／weekday／period／缺值）一律不外露機器碼、不冒完整數值。
_VERIFIED_LAG_UNIT_TEXT: dict = {}

#: 狀態字樣只取既有常數；OK 態不外露字樣。
_STATUS_TEXT: dict = {
    FieldState.OK: None,
    FieldState.MISSING: TEXT_MISSING_NOT_FETCHED,
    FieldState.STALE: ALLOWED_STATUS_PREFIXES["stale"][0],
    FieldState.UNAVAILABLE: TEXT_UNAVAILABLE,
    FieldState.NOT_EVALUATED: TEXT_NOT_EVALUATED,
    JudgementState.UNDETERMINABLE: TEXT_RISK_CAP_UNDETERMINABLE,
}
UNDET = JudgementState.UNDETERMINABLE


# ══════════════════════════════════════════════════════════════════════
# VM 型別
# ══════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class ReasonVM:
    code: str
    text: str | None          # 白話（draft）；未知碼 ⇒ None（呈現層只顯示碼，⛔ 自編說明）
    draft: bool = True


@dataclass(frozen=True)
class CountVM:
    key: str
    label: str                # draft
    value: int | None         # None＝不可得（≠ 0）
    text: str                 # None ⇒ ⬜ 無法判定；0 ⇒ "0"


@dataclass(frozen=True)
class SummaryVM:
    state: FieldState | JudgementState
    status_text: str | None
    headline: str             # 一句摘要（draft 標籤 + 既有字樣）


@dataclass(frozen=True)
class RowVM:
    row_id: str | None
    state: FieldState | JudgementState
    status_text: str | None
    cells: tuple              # tuple[CountVM, ...]（含非整數明細；value None）
    as_of: str | None
    as_of_text: str           # 有值＝資料日；缺＝TEXT_ASOF_MISSING
    source: str | None
    source_text: str          # 有值＝來源；缺＝TEXT_MISSING_NOT_FETCHED
    reasons: tuple            # tuple[ReasonVM, ...]
    scope: str | None = None


@dataclass(frozen=True)
class AxisVM:
    axis_id: str
    order: int                # 1..4
    title: str                # draft
    scope: str | None
    scope_text: str | None    # draft
    summary: SummaryVM        # 第一層
    reasons: tuple            # 第二層：tuple[ReasonVM, ...]
    counts: tuple             # tuple[CountVM, ...]
    rows: tuple               # 第三層：tuple[RowVM, ...]


@dataclass(frozen=True)
class ProvenanceVM:
    as_of: str | None
    as_of_text: str
    source: str | None
    source_text: str
    measured_commit: str | None
    gaps: tuple               # tuple[ReasonVM, ...]


@dataclass(frozen=True)
class FourAxisVM:
    """⛔ 無總分／總燈／加權／overall。`axes` 固定 ①②③④。"""
    axes: tuple
    provenance: ProvenanceVM
    copy_is_draft: bool = REASON_TEXT_DRAFT

    def to_plain_dict(self) -> dict:
        return _plain(self)


def _plain(o: Any) -> Any:
    if o is None or type(o) in (bool, int, float, str):
        return o
    if isinstance(o, Enum):
        return o.value
    if is_dataclass(o) and not isinstance(o, type):
        return {f.name: _plain(getattr(o, f.name)) for f in fields(o)}
    if isinstance(o, (tuple, list)):
        return [_plain(x) for x in o]
    raise TypeError("unsupported type in VM")


# ══════════════════════════════════════════════════════════════════════
# 輸入讀取（全部 fail closed；⛔ 補 0、⛔ raise）
# ══════════════════════════════════════════════════════════════════════
_INVALID = object()
_FIELD_STATE_BY_VALUE = {s.value: s for s in FieldState}


def _dict(v: Any) -> dict | None:
    return v if isinstance(v, dict) else None


def _list(v: Any) -> list | None:
    return list(v) if isinstance(v, (list, tuple)) else None


def _count(v: Any) -> int | None:
    """嚴格非負 int；bool／float／str／負數 ⇒ None（bool 不當 int；None 不變 0）。"""
    return v if type(v) is int and v >= 0 else None


def _str(v: Any) -> str | None:
    return v if isinstance(v, str) and v != "" else None


def _iso_date(v: Any) -> str | None:
    """逐列資料日格式驗證：只收嚴格 ISO `YYYY-MM-DD` 且為真實日曆日；其餘（含時間戳、非 str）⇒ None（走未取得標示）。
    不 import re／datetime（本檔 import 守衛）：以字元檢查＋月天數表（閏年規則）等價 `date.fromisoformat`。"""
    if not isinstance(v, str) or len(v) != 10 or v[4] != "-" or v[7] != "-":
        return None
    ys, ms, ds = v[:4], v[5:7], v[8:]
    if not all(c in "0123456789" for c in ys + ms + ds):
        return None
    y, m, d = int(ys), int(ms), int(ds)
    if y < 1 or not 1 <= m <= 12:
        return None
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    mdays = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[m - 1]
    return v if 1 <= d <= mdays else None


def _codes(v: Any) -> tuple:
    """原因碼清單（只收非空 str；去重保序）。"""
    out: list = []
    for r in (v if isinstance(v, (list, tuple)) else ()):
        if isinstance(r, str) and r and r not in out:
            out.append(r)
    return tuple(out)


def _judgement(d: dict, key: str = "judgement") -> Any:
    """None ⇒ None（可量測）；'undeterminable' ⇒ UNDET；鍵缺／其他（含 FieldState 五態字面值）⇒ _INVALID。

    收窄依據（D1 SHOULD）：payload 各 judgement 欄型別皆為 `JudgementState | None`（four_axis_status_payload 各 dataclass、
    four_axis_data_health 各 judgement=None／UNDETERMINABLE 建構點），且 JudgementState 只有 UNDETERMINABLE 一員。"""
    if key not in d:
        return _INVALID
    v = d[key]
    if v is None:
        return None
    if isinstance(v, str) and v == JudgementState.UNDETERMINABLE.value:
        return UNDET
    return _INVALID      # payload 的 judgement 欄只會是 None／JudgementState.UNDETERMINABLE（FieldState 五態只出現在 field_state 欄）


def _reason_vm(code: str, ctx: str | None = None) -> ReasonVM:
    t = _CONTEXT_REASON_TEXT.get((code, ctx)) if ctx else None
    t = t or REASON_TEXT.get(code)
    return ReasonVM(code=code, text=t.text if t else None, draft=t.draft if t else True)


def _count_vm(key: str, v: Any, axis: str | None = None) -> CountVM:
    n = _count(v)
    lt = _AXIS_LABEL_TEXT.get((axis, key)) or LABEL_TEXT.get(key)
    return CountVM(key=key, label=lt.text if lt else key, value=n,
                   text=str(n) if n is not None else TEXT_RISK_CAP_UNDETERMINABLE)


def _summary(state: FieldState | JudgementState, headline: str) -> SummaryVM:
    return SummaryVM(state=state, status_text=_STATUS_TEXT[state], headline=headline)


def _headline(parts: list) -> str:
    return "；".join(f"{c.label}：{c.text}" for c in parts)


def _row(row_id: Any, state: Any, cells: tuple, reasons: tuple, prov: dict, *, item: Any = None,
         scope: str | None = None) -> RowVM:
    # 逐列資料日／來源只取該項自己的 payload 欄位（`as_of`／`source`）；缺＝「未取得」標示。
    # ⛔ 不以頁級 provenance（量測日、R2 清單路徑）頂替：那不是該項的資料日／來源（R7 D1／D2）。
    # `prov` 保留於簽章僅供呼叫端相容，本函式刻意不讀。
    it = item if isinstance(item, dict) else {}
    as_of = _iso_date(it.get("as_of"))
    src = _str(it.get("source"))   # 無既有「資料來源識別碼」集合可供 L3 引用（見 PR 缺口）⇒ 只擋空值
    return RowVM(
        row_id=_str(row_id), state=state, status_text=_STATUS_TEXT[state], cells=cells,
        as_of=as_of, as_of_text=as_of if as_of else TEXT_ASOF_MISSING,
        source=src, source_text=src if src else TEXT_MISSING_NOT_FETCHED,
        reasons=tuple(_reason_vm(c) for c in reasons), scope=scope)


def _bad_row(prov: dict, why: str = VM_REASON_ITEM_INVALID) -> RowVM:
    return _row(None, UNDET, (), (why,), prov)


def _axis_vm(axis_id: str, *, scope: str | None, summary: SummaryVM, reasons: tuple, counts: tuple,
             rows: tuple, ctx_by_code: dict | None = None) -> AxisVM:
    return AxisVM(
        axis_id=axis_id, order=AXIS_ORDER.index(axis_id) + 1, title=LABEL_TEXT[axis_id].text,
        scope=scope, scope_text=LABEL_TEXT[scope].text if scope in LABEL_TEXT else None,
        summary=summary, reasons=tuple(_reason_vm(c, (ctx_by_code or {}).get(c)) for c in reasons), counts=counts, rows=rows)


def _fail_closed_axis(axis_id: str, codes: tuple, *, scope: str | None = None) -> AxisVM:
    """整軸無法判定（任何缺鍵／型別不符／空容器的最終落點）。計數全 None（≠ 0）。"""
    sc = scope if scope is not None else _EXPECTED_SCOPE.get(axis_id)
    if axis_id == AXIS_CORRECTNESS and "rights_unverified" not in codes:
        codes = ("rights_unverified",) + tuple(codes)      # ② 恆帶「權利未核」
    return _axis_vm(
        axis_id, scope=sc,
        summary=_summary(UNDET, TEXT_RISK_CAP_UNDETERMINABLE),
        reasons=tuple(codes) if codes else (VM_REASON_AXIS_INVALID,), counts=(), rows=())


def _axis_level(j: Any, reasons: tuple, extra: tuple = ()) -> tuple:
    """軸級狀態：恆為「無法判定」；⛔ 由計數推導 OK／STALE／MISSING。
    `j` 只會是 None（可量測但軸級聚合口徑未決 ⇒ 附 axis_aggregate_rule_undefined，待 GPT／客戶）
    或 UNDET（無法判定 ⇒ 無原因時補 reasons_missing）；其餘值已由 `_axis_header` 擋為 judgement_invalid。"""
    codes = reasons + extra
    if j is None:
        return UNDET, codes + (VM_REASON_AXIS_AGGREGATE_RULE_UNDEFINED,)
    return UNDET, codes or (VM_REASON_REASONS_MISSING,)


def _axis_header(axis_id: str, ax: dict | None) -> tuple:
    """共用前置：回 (judgement, reasons, counts_dict, failure_codes|None)。"""
    if ax is None:
        return None, (), {}, (VM_REASON_AXIS_INVALID,)
    j = _judgement(ax)
    if j is _INVALID:
        return None, (), {}, (VM_REASON_JUDGEMENT_INVALID,)
    counts = _dict(ax.get("counts"))
    if counts is None:
        return j, _codes(ax.get("reasons")), {}, None   # counts 缺 ⇒ 各計數 None（≠ 0），由各軸決定是否 fail
    return j, _codes(ax.get("reasons")), counts, None


def _scope_of(axis_id: str, ax: dict) -> tuple:
    """回 (scope, scope_ok)。scope 不符預期 ⇒ scope_ok False（該軸 fail closed）。"""
    exp = _EXPECTED_SCOPE.get(axis_id)
    sc = _str(ax.get("scope"))
    return sc, (exp is None or sc == exp)


# ══════════════════════════════════════════════════════════════════════
# ① 取得完整度
# ══════════════════════════════════════════════════════════════════════
def _acquisition(ax: dict | None, prov: dict) -> AxisVM:
    j, reasons, c, fail = _axis_header(AXIS_ACQUISITION, ax)
    if fail:
        return _fail_closed_axis(AXIS_ACQUISITION, fail)
    counts = tuple(_count_vm(k, c.get(k)) for k in ("denominator_count", "acquired_count", "missing_count"))
    if _count(c.get("denominator_count")) == 0:   # S3：軸級分母 0（含三項全 0）⇒ 三格一律「無法判定」，⛔ 顯示 0
        counts = tuple(_count_vm(k, None) for k in ("denominator_count", "acquired_count", "missing_count"))
        reasons = reasons if "denominator_zero" in reasons else reasons + ("denominator_zero",)
    rows = []
    for it in (_list(ax.get("items")) or []):
        d = _dict(it)
        if d is None:
            rows.append(_bad_row(prov))
            continue
        ij = _judgement(d)
        # S3（R7:43）：分母不是嚴格正整數（None／0／False／0.0／"0"／負數／其他型別）⇒ 該列三格一律「無法判定」、
        # 列狀態不得為 OK、附對應分母原因碼；⛔ 顯示「0」。
        den = d.get("expected_count")
        zero_den = not (type(den) is int and den > 0)
        icells = tuple(_count_vm(k, None if zero_den else d.get(src)) for k, src in
                       (("denominator_count", "expected_count"), ("acquired_count", "acquired_count"),
                        ("missing_count", "missing_count")))
        icodes = _codes(d.get("reasons"))
        miss = _count(d.get("missing_count"))
        if ij is _INVALID:
            st, icodes = UNDET, (VM_REASON_JUDGEMENT_INVALID,)
        elif zero_den:
            st = UNDET
            dc = ("denominator_missing" if den is None else "denominator_zero" if type(den) is int and den == 0
                  else "denominator_invalid")
            icodes = icodes if any(c in icodes for c in ("denominator_missing", "denominator_zero", "denominator_invalid")) \
                else icodes + (dc,)
        elif ij is UNDET or miss is None:
            st = UNDET
            icodes = icodes or (VM_REASON_REASONS_MISSING if ij is UNDET else VM_REASON_COUNTS_MISSING,)
        else:
            st = FieldState.MISSING if miss > 0 else FieldState.OK
        rows.append(_row(d.get("source_id"), st, icells, icodes, prov, item=d))
    missing = counts[2]
    for r in rows:                      # 第二層也要看得到逐來源原因（軸級 reasons 常為空；各來源才自述）
        for rv in r.reasons:
            if rv.code not in reasons:
                reasons = reasons + (rv.code,)
    state, codes = _axis_level(j, reasons)
    return _axis_vm(
        AXIS_ACQUISITION, scope=None, summary=_summary(state, _headline([missing])),
        reasons=codes, counts=counts, rows=tuple(rows))


# ══════════════════════════════════════════════════════════════════════
# ② 結構檢查（恆 fail closed：權利未核）
# ══════════════════════════════════════════════════════════════════════
def _correctness(ax: dict | None, prov: dict) -> AxisVM:
    j, reasons, c, fail = _axis_header(AXIS_CORRECTNESS, ax)
    if fail:
        return _fail_closed_axis(AXIS_CORRECTNESS, fail)
    sc, scope_ok = _scope_of(AXIS_CORRECTNESS, ax)
    codes = ["rights_unverified"] + [r for r in reasons if r != "rights_unverified"]
    if not scope_ok:
        codes.append(VM_REASON_SCOPE_UNEXPECTED)
    counts = tuple(_count_vm(k, c.get(k), AXIS_CORRECTNESS) for k in ("complete_count", "incomplete_count"))
    rows = []
    for it in (_list(ax.get("items")) or []):
        d = _dict(it)
        if d is None:
            rows.append(_bad_row(prov))
            continue
        icodes = ["rights_unverified"] + [r for r in _codes(d.get("reasons")) if r != "rights_unverified"]
        miss = _codes(d.get("missing_fields"))
        cells = (CountVM(key="missing_fields", label="missing_fields", value=len(miss) if miss else 0,
                         text=",".join(miss) if miss else "-"),)
        # fail closed：不論 payload 的 judgement／checked 為何，② 任何列都不放行。
        rows.append(_row(d.get("record_id"), UNDET, cells, tuple(icodes), prov,
                         item=d, scope=_str(d.get("scope"))))
    headline = LABEL_TEXT[SCOPE_STRUCTURAL_ONLY].text
    return _axis_vm(
        AXIS_CORRECTNESS, scope=sc if sc else SCOPE_STRUCTURAL_ONLY,
        summary=_summary(UNDET, headline), reasons=tuple(codes), counts=counts, rows=tuple(rows))


# ══════════════════════════════════════════════════════════════════════
# ③ 新鮮度（僅 DEC-029 原射程）
# ══════════════════════════════════════════════════════════════════════
def _freshness(ax: dict | None, prov: dict) -> AxisVM:
    j, reasons, c, fail = _axis_header(AXIS_FRESHNESS, ax)
    if fail:
        return _fail_closed_axis(AXIS_FRESHNESS, fail)
    sc, scope_ok = _scope_of(AXIS_FRESHNESS, ax)
    keys = ("fresh_count", "stale_count", "out_of_scope_count", "complete_count", "incomplete_count")
    counts = tuple(_count_vm(k, c.get(k), AXIS_FRESHNESS) for k in keys)
    rows = []
    all_bound = bool(_list(ax.get("items")))
    for it in (_list(ax.get("items")) or []):
        d = _dict(it)
        if d is None:
            all_bound = False
            rows.append(_bad_row(prov))
            continue
        ij = _judgement(d)
        fs = _FIELD_STATE_BY_VALUE.get(d.get("field_state")) if isinstance(d.get("field_state"), str) else None
        # S3（c7581270667）：無「已核 policy 綁定」不輸出符合時效／過期。producer 端目前沒有此欄（GAP，不推算）⇒ 恆未綁定。
        bound = d.get("policy_bound") is True
        all_bound = all_bound and bound
        lag, unit = _count(d.get("lag")), _str(d.get("lag_unit"))
        unit_text = _VERIFIED_LAG_UNIT_TEXT.get(unit) if unit else None
        if lag is not None and unit_text:          # 單位已核：才給完整數值＋單位字
            lag_text = f"{lag} {unit_text}"
        else:                                      # 單位未核／缺：不外露機器碼、不冒完整數值（fail closed）
            lag, lag_text = None, TEXT_RISK_CAP_UNDETERMINABLE
        cells = (CountVM(key="lag", label=LABEL_TEXT["lag"].text, value=lag, text=lag_text),)
        icodes = _codes(d.get("reasons"))
        if ij is _INVALID:
            st, icodes = UNDET, (VM_REASON_JUDGEMENT_INVALID,)
        elif ij is UNDET:
            st, icodes = UNDET, icodes or (VM_REASON_REASONS_MISSING,)
        elif fs is None:
            st, icodes = UNDET, icodes + (VM_REASON_ITEM_INVALID,)
        elif not bound:
            st, icodes = UNDET, icodes + (VM_REASON_FRESHNESS_POLICY_UNBOUND,)
        else:
            st = fs
        rows.append(_row(d.get("item_id"), st, cells, icodes, prov, item=d, scope=_str(d.get("scope"))))
    extra = ()
    if not all_bound:   # 任一項未綁定 ⇒ 依賴 policy 的計數（符合時效／過期／已判／判不出）一律不外露（None≠0），範圍外數與政策無關保留
        counts = tuple(_count_vm(k, None, AXIS_FRESHNESS) if k != "out_of_scope_count" else cv
                       for k, cv in zip(keys, counts))
        extra = (VM_REASON_FRESHNESS_POLICY_UNBOUND,)
    headline = _headline([counts[0], counts[1], counts[2]])
    # ③ 軸級：只取 payload judgement；無則無法判定＋axis_aggregate_rule_undefined（⛔ 由 fresh／stale 計數推導）。
    state, codes = _axis_level(j, reasons, ((VM_REASON_SCOPE_UNEXPECTED,) if not scope_ok else ()) + extra)
    return _axis_vm(
        AXIS_FRESHNESS, scope=sc if scope_ok else _EXPECTED_SCOPE[AXIS_FRESHNESS],
        summary=_summary(state, headline), reasons=codes, counts=counts, rows=tuple(rows))


# ══════════════════════════════════════════════════════════════════════
# ④ OneBrain 分析完整度（僅各段有值比例）
# ══════════════════════════════════════════════════════════════════════
#: ④ 逐段「未採用」(valued=False) 的 withheld_reason → 狀態。機器語意：shared/decision_digest_coverage.py:59-66。
#: 只映射到既有五態＋UNDETERMINABLE 與既有 L1 字樣（DEC-124；⛔ 新增狀態／字串）。
#:   stale        → STALE（證據存在、僅過期；⛔ 說成「資料未取得」）
#:   undetermined → UNDET（新鮮度／抓取結果無法判定；⛔ 說成「資料未取得」）
#:   no_stamp／fetch_failed → MISSING（沒有證據或無日期戳／上游抓取明確失敗＝確實沒取得）
#:   fetch_failed 不升級為 UNAVAILABLE：語意會升級成警示（AI2 裁示）。
#: GAP（無既有核定狀態／字樣可貼切承接 → 維持原行為 MISSING，待客戶／GPT 裁示，⛔ 自編）：
#:   pit_violation（證據在但違規）、partial（證據在但只部分可用）、not_loaded（證據可用但上游未載入；
#:   已查證：_STATUS_TEXT 無任何狀態渲染 TEXT_NOT_LOADED「⬜ 尚未載入」，
#:   NOT_EVALUATED 列字樣為「⬜ 尚未評估」；且 test_four_axis_vm.py 斷言 not_loaded 列為 MISSING ⇒ 維持 gap）；無 withheld_reason／未知碼亦維持 MISSING。
_WITHHELD_STATE: dict = {
    "stale": FieldState.STALE,
    "undetermined": UNDET,
    "no_stamp": FieldState.MISSING,
    "fetch_failed": FieldState.MISSING,
}


def _withheld_state(wr: str | None):
    return _WITHHELD_STATE.get(wr, FieldState.MISSING) if wr else FieldState.MISSING


def _onebrain(ax: dict | None, prov: dict) -> AxisVM:
    j, reasons, c, fail = _axis_header(AXIS_ONEBRAIN, ax)
    if fail:
        return _fail_closed_axis(AXIS_ONEBRAIN, fail)
    sc, scope_ok = _scope_of(AXIS_ONEBRAIN, ax)
    counts = tuple(_count_vm(k, c.get(k)) for k in ("valued_segment_count", "segment_count"))
    valued, total = counts[0].value, counts[1].value
    rows = []
    for s in (_list(ax.get("segments")) or []):
        d = _dict(s)
        if d is None or not isinstance(d.get("valued"), bool) or _str(d.get("segment")) is None:
            rows.append(_bad_row(prov, "segment_invalid"))
            continue
        wr = _str(d.get("withheld_reason"))
        st = FieldState.OK if d["valued"] else _withheld_state(wr)
        cells = (CountVM(key="valued", label=LABEL_TEXT["valued"].text, value=1 if d["valued"] else 0,
                         text="1" if d["valued"] else "0"),)
        rows.append(_row(d["segment"], st, cells, (wr,) if wr else (), prov, item=d))
    for u in (_list(ax.get("uncovered_items")) or []):
        d = _dict(u)
        if d is None or _str(d.get("item")) is None:
            rows.append(_bad_row(prov))
            continue
        rows.append(_row(d["item"], FieldState.NOT_EVALUATED, (), (), prov))
    for p in (_list(ax.get("segment_problems")) or []):
        d = _dict(p)
        pr = _str(d.get("problem")) if d else None
        if pr is None:
            rows.append(_bad_row(prov))
            continue
        wr = _str(d.get("withheld_reason"))
        rows.append(_row(d.get("segment"), UNDET, (), (pr,) + ((wr,) if wr else ()), prov, item=d))
    headline = _headline([counts[0], counts[1]])
    state, codes = _axis_level(j, reasons, (VM_REASON_SCOPE_UNEXPECTED,) if not scope_ok else ())
    ctx: dict = {}
    if valued is None or total is None or valued > total:
        codes = codes + (VM_REASON_COUNTS_MISSING,)
    elif total == 0:       # 0／0：分母為 0 ⇒ 附 denominator_missing（不除以 0、不補 0；軸級狀態恆為無法判定）
        if "denominator_missing" not in codes:          # 僅 VM 自行附加者用④零分母字樣；payload 帶來者仍屬①未知
            ctx["denominator_missing"] = CTX_ZERO_DENOMINATOR
        codes = codes + ("denominator_missing",)
    return _axis_vm(
        AXIS_ONEBRAIN, scope=sc if scope_ok else _EXPECTED_SCOPE[AXIS_ONEBRAIN],
        summary=_summary(state, headline), reasons=codes, counts=counts, rows=tuple(rows), ctx_by_code=ctx)


# ══════════════════════════════════════════════════════════════════════
# 入口
# ══════════════════════════════════════════════════════════════════════
_BUILDERS = {
    AXIS_ACQUISITION: _acquisition, AXIS_CORRECTNESS: _correctness,
    AXIS_FRESHNESS: _freshness, AXIS_ONEBRAIN: _onebrain,
}


def _provenance(p: dict, gaps: Any) -> ProvenanceVM:
    as_of, src = _str(p.get("as_of")), _str(p.get("source"))
    return ProvenanceVM(
        as_of=as_of, as_of_text=as_of if as_of else TEXT_ASOF_MISSING,
        source=src, source_text=src if src else TEXT_MISSING_NOT_FETCHED,
        measured_commit=_str(p.get("measured_commit")),
        gaps=tuple(_reason_vm(g) for g in _codes(gaps)))


def build_four_axis_vm(payload: Any) -> FourAxisVM:
    """純函式。任何輸入（None／[]／{}／型別錯／缺鍵）都回完整四軸 VM，缺的軸＝無法判定＋原因碼；不 raise。"""
    top = _dict(payload)
    gaps: Any = ()
    if top is not None and "axes" not in top and isinstance(top.get("payload"), dict):
        gaps = top.get("provenance_gaps")
        top = top["payload"]
    prov = _dict(top.get("provenance")) if top is not None else None
    if top is None or prov is None and top.get("axes") is None:
        bad = (VM_REASON_PAYLOAD_INVALID,)
        return FourAxisVM(axes=tuple(_fail_closed_axis(a, bad) for a in AXIS_ORDER),
                          provenance=_provenance({}, gaps))
    prov = prov or {}
    by_id: dict = {}
    dup: set = set()
    for a in (_list(top.get("axes")) or []):
        aid = a.get("axis_id") if isinstance(a, dict) else None
        if isinstance(aid, str):
            if aid in by_id:
                dup.add(aid)
            else:
                by_id[aid] = a
    axes = []
    for aid in AXIS_ORDER:
        if aid in dup:
            axes.append(_fail_closed_axis(aid, (VM_REASON_AXIS_INVALID,)))
        elif aid not in by_id:
            axes.append(_fail_closed_axis(aid, (VM_REASON_AXIS_MISSING,)))
        else:
            try:
                axes.append(_BUILDERS[aid](by_id[aid], prov))
            except (KeyError, TypeError, ValueError, AttributeError, IndexError):
                axes.append(_fail_closed_axis(aid, (VM_REASON_AXIS_INVALID,)))   # 明示無法判定，非靜默吞
    return FourAxisVM(axes=tuple(axes), provenance=_provenance(prov, gaps))


__all__ = [
    "AXIS_ORDER", "REASON_TEXT", "REASON_TEXT_DRAFT", "LABEL_TEXT", "DraftText",
    "ReasonVM", "CountVM", "SummaryVM", "RowVM", "AxisVM", "ProvenanceVM", "FourAxisVM",
    "build_four_axis_vm",
]
