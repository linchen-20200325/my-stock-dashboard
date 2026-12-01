"""src/services/financial_evidence_fact_service.py — 財報證據「事實」映射（L3，離線純函式，MJ 成對映射）。

單一職責：把 L2 ``AdaptedEvidence(evidence, gaps, currency)`` 轉成一個 frozen、可 hash 的
``FinancialEvidenceFact``。**只回事實，不下判斷。** 證據、缺口、幣別**三件成對保留**；缺值原因與
發布時點（PIT）**不升格、不改寫**。

════════════════════════════════════════════════════════════════════
輸入限制（必讀）
════════════════════════════════════════════════════════════════════
- **只吃 ``AdaptedEvidence``**（``financial_period_adapter.build_evidence_from_raw`` 的結果）。
  **舊 ``financial_health_engine`` 的輸出不得餵入**：其 legacy ``_v()`` 把「查無」「真 0」「被重置」
  全部壓成 ``0.0``（missing → 0），從輸出端無法回溯，本層不接受、也無從辨識。
- 本層**無 producer、無 caller、無 UI 文案**（0 production caller）。不新增 fetcher／cache／來源。

════════════════════════════════════════════════════════════════════
狀態語意（``FieldState`` 只用三種：OK／MISSING／UNAVAILABLE）
════════════════════════════════════════════════════════════════════
科目（``FinancialItemFact``）：
- 有值 → ``OK``（含來源明示的真 0：``0.0`` 仍是 ``OK``；``-0.0`` 正規化為 ``+0.0``）。
- 缺口 ``conflicting_observations`` → ``UNAVAILABLE``：**僅**用於「同科目多筆觀測互相矛盾」
  （資料自相矛盾，不是「沒有」）。
- 其餘 7 個缺口碼 → ``MISSING``。``gap_code`` 原樣保留（**機器碼，不是使用者文案**），
  ``gap_detail`` 為 adapter 的診斷文字原樣保留。
- 缺值 ≠ 0：本層**絕不**補 0、補中性值、補估值；``legacy_default_zero`` 一律是 ``MISSING`` + ``None``。
指標（``FinancialMetricFact``）：
- pack status ``ok`` → ``OK``（有限 float、無 reason_code）。
- ``unknown`` / ``not_applicable``（及任何非 ok，如 ``unit_anomaly`` ／ ``inconsistent_input`` ／
  ``invalid_negative_input`` ／ ``basis_unknown``）→ ``MISSING``，``value=None``，``reason_code`` 原樣保留。

════════════════════════════════════════════════════════════════════
本層刻意不做（日後接線須另案）
════════════════════════════════════════════════════════════════════
- **``FinancialEvidenceFact`` 本身不判 STALE**：事實物件不含新鮮度欄位、不使用 ``STALE``、
  ``NOT_EVALUATED``、``JudgementState``，``_ALLOWED_STATES`` 不變。新鮮度由**獨立純函式**
  ``judge_financial_evidence_freshness(fact, today=...)`` 提供（回傳獨立的 ``FinancialFreshnessJudgement``，
  **不回寫 fact**），其規則**全部委派** ``shared/staleness.quarterly_*``（不自訂期限、不新增天數常數）。
  該函式目前**仍 0 caller、仍不得接 UI**，須另案核准。⚠️ **``OK`` 的舊期財報不代表新鮮**：``OK`` 只說
  「這期有這個值」，不說「這期仍是最新一期」；``current`` 也**不是**資料正確、**不是** PIT 已驗證、
  **不是**投資判斷，``unknown`` **不等於** ``current``。
- **PIT 不升格**：``period_end``（期間結束日）與 ``published_at``（來源宣告發布日）分欄保存，
  **``period_end`` 不得被當成公告日**；``pit_status`` 原樣傳遞（只有 ``unknown_publication_date`` /
  ``published_at_declared`` 兩值，永不出現「已驗證」），且須與 ``published_at`` 一致。
- **不換算、不改幣別**：``currency`` 與 ``unit`` 原樣保留（不 strip、不改大小寫）。
- 不含任何分數、分級、燈號、判讀詞；不產出使用者可見文案（``gap_code`` ／ ``reason_code`` 皆為機器碼）。

════════════════════════════════════════════════════════════════════
成對不變量（由 ``build_financial_evidence_fact`` 驗證，違反一律 raise ``FinancialEvidenceFactError``）
════════════════════════════════════════════════════════════════════
範圍說明：下列不變量的**完整驗證**在 ``build_financial_evidence_fact``（針對 ``AdaptedEvidence`` 輸入）。
直接建構三個輸出 dataclass 時，其 ``__post_init__`` 只做**輸出形狀**的備援檢查：
科目／指標自身的狀態與值一致性、``FinancialEvidenceFact`` 的 tuple 型別、``len(items)==15`` 與
``len(metrics)==8`` 且名稱依序等於 ``ITEM_NAMES`` / ``METRIC_NAMES``、各字串欄位非空、幣別非空、
``basis`` / ``company_type`` 在允許集內、PIT 與 ``published_at`` 一致；**不含**缺口成對與時間大小關係
（那些只有 builder 看得到 ``AdaptedEvidence``）。
**病態子類防線**：str／date／datetime／float 的子類（覆寫 ``strip`` ／ ``isoformat`` ／ ``__hash__`` ／
``__float__`` 等）一律改用基底型別的方法讀取、輸出正規化為精確 str／float，無法偽造輸出。
``fetched_at`` 的 ``utcoffset()`` 只讀一次，輸出 ISO 字串回讀後的 offset 必須等於該次讀值，否則 raise。
1. 型別：``AdaptedEvidence`` / ``FinancialEvidence`` / ``tuple[AdapterGap, ...]``。
2. 缺口集合恰等於「值為 None 的科目集合」、缺口科目不重複 ⇒ 每個科目恰有「值」或「缺口」其一。
3. ``evidence.items`` 鍵集合恰等於 ``ITEM_NAMES``；非 None 值須為有限 ``float``（拒 bool／int／NaN／inf）。
4. ``evidence.input_issues`` 非空 → 固定 raise（不靜默丟棄）。
5. ``evidence.metrics`` 鍵與順序恰等於 ``METRIC_NAMES``，且各自符合 ``EvidenceMetric`` 的 ok／非 ok 規則。
6. ``currency`` 為非空字串（原樣保留）。
7. 時間：``period_end`` 純 date；``published_at`` 為 None 或純 date 且不早於 ``period_end``；
   ``fetched_at`` 為 tz-aware datetime，ISO 字串保留原 offset（不轉 UTC）。
8. ``pit_status`` 與 ``published_at`` 一致。
9. ``basis`` ∈ ``BASIS_VALUES`` 或 None；``company_type`` ∈ ``COMPANY_TYPES``。
10. ``limitations`` 原樣轉 ``tuple[str]``。

§8.2 layer：L3 —— 零 I/O、零時鐘、零隨機、零 streamlit；只 import 標準庫、``src.compute.health.*``、
``shared.ui2_contract.models`` 與 ``shared.staleness``（L0，僅新鮮度判定；不 import ``src.data``、不 import UI2 VM 層）。
不改輸入。
"""
from __future__ import annotations

import datetime as _dt
import math
from collections.abc import Mapping as _AbcMapping
from dataclasses import dataclass

from shared.staleness import (
    expected_latest_data_quarter,
    quarterly_publication_due,
    quarterly_release_status,
)
from shared.ui2_contract.models import FieldState
from src.compute.health.financial_health_evidence import (
    BASIS_VALUES,
    COMPANY_TYPES,
    ITEM_NAMES,
    METRIC_NAMES,
    PIT_DECLARED,
    PIT_UNKNOWN,
    REASON_CODES,
    STATUS_NOT_APPLICABLE,
    STATUS_OK,
    STATUS_UNKNOWN,
    EvidenceMetric,
    FinancialEvidence,
)
from src.compute.health.financial_period_adapter import (
    GAP_CONFLICTING_OBSERVATIONS,
    GAP_LEGACY_ANOMALY_RESET,
    GAP_LEGACY_DEFAULT_ZERO,
    GAP_NON_FINITE_VALUE,
    GAP_NOT_OBSERVED,
    GAP_SOURCE_ABSENT,
    GAP_UNREPRESENTABLE_VALUE,
    GAP_VALUE_MISSING_FOR_REPORTED,
    AdaptedEvidence,
    AdapterGap,
)

#: 缺口碼 → 狀態的**唯一**對映（⛔ 不在他處另寫一份；測試鎖「鍵集合 == GAP_REASON_CODES」）。
#: 只有「同科目多筆互相矛盾」是 UNAVAILABLE；其餘皆為 MISSING（沒有取得有效值）。
GAP_STATE: dict[str, FieldState] = {
    GAP_NOT_OBSERVED: FieldState.MISSING,
    GAP_SOURCE_ABSENT: FieldState.MISSING,
    GAP_LEGACY_DEFAULT_ZERO: FieldState.MISSING,       # legacy 假 0：絕不是 OK / 0
    GAP_LEGACY_ANOMALY_RESET: FieldState.MISSING,
    GAP_NON_FINITE_VALUE: FieldState.MISSING,
    GAP_CONFLICTING_OBSERVATIONS: FieldState.UNAVAILABLE,   # 資料自相矛盾（非「缺」），不給值
    GAP_VALUE_MISSING_FOR_REPORTED: FieldState.MISSING,
    GAP_UNREPRESENTABLE_VALUE: FieldState.MISSING,
}

#: pack 指標 status → 狀態的**唯一**對映（非 ok 一律 MISSING；測試鎖「鍵集合 == STATUSES」）。
METRIC_STATE: dict[str, FieldState] = {
    STATUS_OK: FieldState.OK,
    STATUS_UNKNOWN: FieldState.MISSING,
    STATUS_NOT_APPLICABLE: FieldState.MISSING,
}

#: 本層輸出可出現的狀態（其餘 STALE／NOT_EVALUATED 一律不用）。
_ALLOWED_STATES = frozenset({FieldState.OK, FieldState.MISSING, FieldState.UNAVAILABLE})


class FinancialEvidenceFactError(ValueError):
    """成對映射的輸入違反不變量（§1 Fail Loud）。訊息說明具體原因。"""


def _fail(msg: str) -> None:
    raise FinancialEvidenceFactError(msg)


def _pos_zero(x: float) -> float:
    """負零正規化：``-0.0 + 0.0 == +0.0``，其餘值不變（輸出不得出現 -0.0）。"""
    return x + 0.0


def _is_neg_zero(x: float) -> bool:
    return x == 0.0 and math.copysign(1.0, x) < 0.0


def _is_real_float(x: object) -> bool:
    return isinstance(x, float) and not isinstance(x, bool)


def _is_nonempty_str(x: object) -> bool:
    """非空字串（以基底 ``str.strip`` 判定，子類覆寫的 ``strip`` 說謊也無效）。"""
    return isinstance(x, str) and bool(str.strip(x))


def _plain_str(x: object, what: str) -> str:
    """str（含子類）→ 內容相同的**精確 str**；非 str → raise。後續比對／輸出不再碰子類的覆寫方法。"""
    if not isinstance(x, str):
        _fail(f"{what} 必須是 str，收到 {type(x).__name__}")
    return str.__str__(x)


def _plain_date(x: object, what: str) -> _dt.date:
    """純 date（拒 datetime）→ 精確 date（經基底 ``date.isoformat`` 取值，子類覆寫無效）。"""
    if not isinstance(x, _dt.date) or isinstance(x, _dt.datetime):
        _fail(f"{what} 必須是純 datetime.date（不接受 datetime），收到 {type(x).__name__}")
    return _dt.date.fromisoformat(_dt.date.isoformat(x))


# ── 輸出契約（frozen、可 hash；日期／時間為 ISO str）──────────────────────────

@dataclass(frozen=True)
class FinancialItemFact:
    """單一科目事實。``value`` 與 ``gap_code`` **恰一者非 None**；缺值 ≠ 0。"""

    item: str
    state: FieldState
    value: float | None
    gap_code: str | None
    gap_detail: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.item, str) or self.item not in ITEM_NAMES:
            _fail(f"FinancialItemFact.item 不在 ITEM_NAMES：{self.item!r}")
        if not isinstance(self.state, FieldState) or self.state not in _ALLOWED_STATES:
            _fail(f"{self.item}：state 只允許 OK／MISSING／UNAVAILABLE，收到 {self.state!r}")
        if (self.value is None) == (self.gap_code is None):
            _fail(f"{self.item}：value 與 gap_code 必須恰一者非 None（value={self.value!r}, gap_code={self.gap_code!r}）")
        if self.value is not None:
            if not _is_real_float(self.value) or not math.isfinite(self.value) or _is_neg_zero(self.value):
                _fail(f"{self.item}：value 必須是有限 float 且不得為 -0.0（收到 {self.value!r}）")
            if self.state is not FieldState.OK:
                _fail(f"{self.item}：有值時 state 必須是 OK（收到 {self.state!r}）")
            if self.gap_detail is not None:
                _fail(f"{self.item}：有值時不得帶 gap_detail")
        else:
            if self.state is FieldState.OK:
                _fail(f"{self.item}：無值時 state 不得是 OK")
            if not isinstance(self.gap_code, str) or self.gap_code not in GAP_STATE:
                _fail(f"{self.item}：gap_code 不合法：{self.gap_code!r}")
            if GAP_STATE[self.gap_code] is not self.state:
                _fail(f"{self.item}：gap_code={self.gap_code!r} 與 state={self.state!r} 不一致（見 GAP_STATE）")
            if not isinstance(self.gap_detail, str):
                _fail(f"{self.item}：gap_detail 必須是 str")


@dataclass(frozen=True)
class FinancialMetricFact:
    """單一比率事實。``value`` 只有 ``state == OK`` 才非 None；非 ok 的 ``reason_code`` 原樣保留。"""

    name: str
    state: FieldState
    value: float | None
    unit_label: str
    reason_code: str | None
    formula_id: str
    inputs: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name not in METRIC_NAMES:
            _fail(f"FinancialMetricFact.name 不在 METRIC_NAMES：{self.name!r}")
        if self.state not in (FieldState.OK, FieldState.MISSING) or not isinstance(self.state, FieldState):
            _fail(f"{self.name}：state 只允許 OK／MISSING，收到 {self.state!r}")
        if self.state is FieldState.OK:
            if (not _is_real_float(self.value) or not math.isfinite(self.value)
                    or _is_neg_zero(self.value) or self.reason_code is not None):
                _fail(f"{self.name}：OK 必須有限 float value（非 -0.0）且無 reason_code")
        else:
            if self.value is not None or not _is_nonempty_str(self.reason_code):
                _fail(f"{self.name}：非 OK 必須 value=None 且帶非空 reason_code")
            if self.reason_code not in REASON_CODES:
                _fail(f"{self.name}：reason_code 不在 REASON_CODES：{self.reason_code!r}")
        if not isinstance(self.unit_label, str) or not isinstance(self.formula_id, str):
            _fail(f"{self.name}：unit_label／formula_id 必須是 str")
        if not isinstance(self.inputs, tuple) or not all(isinstance(i, str) for i in self.inputs):
            _fail(f"{self.name}：inputs 必須是 tuple[str, ...]")


@dataclass(frozen=True)
class FinancialEvidenceFact:
    """單期財報證據事實。無任何分數、標籤或操作語意欄位。

    ``period_end``（期間結束日）與 ``published_at``（來源宣告發布日）**分開**保存；
    ``period_end`` 不是公告日。``fetched_at`` 保留原 offset 的 ISO 字串。
    """

    period_end: str
    published_at: str | None
    fetched_at: str
    source: str
    unit: str
    basis: str | None
    company_type: str
    pit_status: str
    currency: str
    items: tuple[FinancialItemFact, ...]
    metrics: tuple[FinancialMetricFact, ...]
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple) or not isinstance(self.metrics, tuple) \
                or not isinstance(self.limitations, tuple):
            _fail("items／metrics／limitations 必須是 tuple")
        if tuple(getattr(i, "item", None) for i in self.items) != ITEM_NAMES \
                or not all(isinstance(i, FinancialItemFact) for i in self.items):
            _fail("items 必須恰為 15 個 FinancialItemFact 且依 ITEM_NAMES 順序")
        if tuple(getattr(m, "name", None) for m in self.metrics) != METRIC_NAMES \
                or not all(isinstance(m, FinancialMetricFact) for m in self.metrics):
            _fail("metrics 必須恰為 8 個 FinancialMetricFact 且依 METRIC_NAMES 順序")
        for fname in ("period_end", "fetched_at", "source", "unit", "currency"):
            if not _is_nonempty_str(getattr(self, fname)):
                _fail(f"{fname} 必須是非空 str")
        if self.published_at is not None and not _is_nonempty_str(self.published_at):
            _fail("published_at 必須是 None 或非空 str")
        if self.basis is not None and (not isinstance(self.basis, str) or self.basis not in BASIS_VALUES):
            _fail(f"basis 不合法：{self.basis!r}")
        if not isinstance(self.company_type, str) or self.company_type not in COMPANY_TYPES:
            _fail(f"company_type 不合法：{self.company_type!r}")
        if not all(isinstance(s, str) for s in self.limitations):
            _fail("limitations 每個元素必須是 str")
        if (self.published_at is None) != (self.pit_status == PIT_UNKNOWN) \
                or self.pit_status not in (PIT_UNKNOWN, PIT_DECLARED):
            _fail(f"pit_status={self.pit_status!r} 與 published_at={self.published_at!r} 不一致")


# ── 驗證小函式（各自單一職責，供測試突變）─────────────────────────────────────

def _check_currency(currency: object) -> str:
    """幣別：非空字串；**原樣保留**（不 strip、不改大小寫、不換算）。"""
    if not _is_nonempty_str(currency):
        _fail(f"currency 必須是非空字串，收到 {currency!r}")
    return _plain_str(currency, "currency")


def _check_input_issues(evidence: FinancialEvidence) -> None:
    """``input_issues`` 非空 → 固定 raise（不靜默丟棄、不帶出）。"""
    issues = evidence.input_issues
    if not isinstance(issues, (tuple, list)):
        _fail(f"evidence.input_issues 必須是 tuple，收到 {type(issues).__name__}")
    if len(issues) > 0:
        shown = [str(i) for i in issues[:5]]
        _fail(f"evidence.input_issues 非空（{len(issues)} 筆：{shown}）；本層不接受帶輸入問題的證據")


def _check_times(evidence: FinancialEvidence) -> tuple[str, str | None, str]:
    """期間結束日／發布日／取得時間 → ISO 字串（fetched_at 保留原 offset）。

    日期一律經基底 ``date.isoformat`` 取值；``fetched_at`` 的 ``utcoffset()`` 只讀**一次**，
    輸出 ISO 字串回讀後的 offset 必須等於該次讀值（防 tzinfo 每次回不同值）。
    """
    pe = _plain_date(evidence.period_end, "period_end")
    raw_pa = evidence.published_at
    pa = None if raw_pa is None else _plain_date(raw_pa, "published_at")
    if pa is not None and pa < pe:
        _fail(f"published_at {pa.isoformat()} 早於 period_end {pe.isoformat()}（不可能）")
    fa = evidence.fetched_at
    if not isinstance(fa, _dt.datetime):
        _fail(f"fetched_at 必須是 datetime，收到 {type(fa).__name__}")
    offset = _dt.datetime.utcoffset(fa)                      # 只讀一次（可能丟例外 → 由入口收斂）
    if offset is None:
        _fail("fetched_at 必須是 tz-aware datetime（utcoffset 不得為 None）")
    iso = _dt.datetime.isoformat(fa)
    try:
        back = _dt.datetime.fromisoformat(iso).utcoffset()
    except ValueError:
        back = None
    if back is None or back != offset:
        _fail(f"fetched_at 的 ISO 輸出 offset（{back!r}）與檢查時的 offset（{offset!r}）不一致")
    return pe.isoformat(), (None if pa is None else pa.isoformat()), iso


def _check_pit(evidence: FinancialEvidence) -> str:
    """``pit_status`` 必須是 pack 定義的兩值之一，且與 ``published_at`` 一致；原樣傳遞（不升格）。"""
    pit = _plain_str(evidence.pit_status, "pit_status")
    if pit not in (PIT_UNKNOWN, PIT_DECLARED):
        _fail(f"pit_status 不合法：{pit!r}（只允許 {PIT_UNKNOWN!r} / {PIT_DECLARED!r}）")
    declared = evidence.published_at is not None
    if declared != (pit == PIT_DECLARED):
        _fail(f"pit_status={pit!r} 與 published_at={evidence.published_at!r} 不一致")
    return pit


def _check_labels(evidence: FinancialEvidence) -> tuple[str, str, str | None, str]:
    """source／unit／basis／company_type 的型別與允許集。原樣傳遞（正規化為精確 str）。"""
    out: dict[str, str] = {}
    for fname in ("source", "unit"):
        v = getattr(evidence, fname)
        if not _is_nonempty_str(v):
            _fail(f"{fname} 必須是非空字串")
        out[fname] = _plain_str(v, fname)
    basis = evidence.basis
    if basis is not None:
        basis = _plain_str(basis, "basis") if isinstance(basis, str) else basis
        if not isinstance(basis, str) or basis not in BASIS_VALUES:
            _fail(f"basis 不合法：{basis!r}（允許 {BASIS_VALUES} 或 None）")
    ctype = evidence.company_type
    ctype = _plain_str(ctype, "company_type") if isinstance(ctype, str) else ctype
    if not isinstance(ctype, str) or ctype not in COMPANY_TYPES:
        _fail(f"company_type 不合法：{ctype!r}（允許 {COMPANY_TYPES}）")
    return out["source"], out["unit"], basis, ctype


def _normalize_items(items: object) -> dict[str, float | None]:
    """鍵集合恰為 ITEM_NAMES；非 None 值須為有限 float；-0.0 → +0.0。每個值只讀一次。"""
    if not isinstance(items, _AbcMapping):
        _fail(f"evidence.items 必須是 Mapping，收到 {type(items).__name__}")
    keys = list(items)
    if len(keys) != len(ITEM_NAMES) or set(keys) != set(ITEM_NAMES):
        missing = [n for n in ITEM_NAMES if n not in keys]
        extra = [repr(k) for k in keys if k not in ITEM_NAMES]
        _fail(f"evidence.items 鍵集合必須恰等於 ITEM_NAMES（缺 {missing}；多 {extra}）")
    out: dict[str, float | None] = {}
    for name in ITEM_NAMES:
        v = items[name]
        if v is None:
            out[name] = None
            continue
        if not _is_real_float(v):
            _fail(f"科目 {name} 值型別不合法：{type(v).__name__}（只收有限 float 或 None，不收 bool／int）")
        f = float.__float__(v)                               # 基底讀取：float 子類覆寫 __float__ 無效
        if not math.isfinite(f):
            _fail(f"科目 {name} 值非有限（NaN／inf 不可能出現在 adapter 輸出）")
        out[name] = _pos_zero(f)
    return out


def _pair_gaps(values: dict[str, float | None], gaps: object) -> dict[str, AdapterGap]:
    """缺口與「值為 None 的科目」必須一對一：無重複、集合恰等；缺口碼須在 ``GAP_STATE`` 內。

    回傳的 ``AdapterGap`` 內容已正規化為精確 str（子類覆寫的方法無法影響後續輸出）。
    """
    if not isinstance(gaps, tuple):
        _fail(f"adapted.gaps 必須是 tuple，收到 {type(gaps).__name__}")
    by_item: dict[str, AdapterGap] = {}
    dups: list[str] = []
    for g in gaps:
        if not isinstance(g, AdapterGap):
            _fail(f"adapted.gaps 的元素必須是 AdapterGap，收到 {type(g).__name__}")
        item = _plain_str(g.item, "gap.item")
        if item not in ITEM_NAMES:
            _fail(f"gap.item 不在 ITEM_NAMES：{item!r}")
        code = _plain_str(g.reason_code, "gap.reason_code")
        if code not in GAP_STATE:
            _fail(f"gap.reason_code 未知：{code!r}（科目 {item}）")
        detail = _plain_str(g.detail, "gap.detail")
        if item in by_item:
            dups.append(item)
        by_item[item] = AdapterGap(item=item, reason_code=code, detail=detail)
    if dups:
        _fail(f"gaps 含重複科目：{sorted(set(dups))}")
    none_items = {n for n in ITEM_NAMES if values[n] is None}
    if set(by_item) != none_items:
        no_gap = [n for n in ITEM_NAMES if n in none_items and n not in by_item]
        extra_gap = [n for n in ITEM_NAMES if n in by_item and n not in none_items]
        _fail(f"gaps 與缺值科目不成對（值為 None 卻無缺口：{no_gap}；有值卻帶缺口：{extra_gap}）")
    return by_item


def _item_facts(values: dict[str, float | None], gap_by_item: dict[str, AdapterGap]
                ) -> tuple[FinancialItemFact, ...]:
    out: list[FinancialItemFact] = []
    for name in ITEM_NAMES:                                  # 依 ITEM_NAMES 順序
        v = values[name]
        if v is not None:
            out.append(FinancialItemFact(name, FieldState.OK, v, None, None))
        else:
            g = gap_by_item[name]
            out.append(FinancialItemFact(name, GAP_STATE[g.reason_code], None, g.reason_code, g.detail))
    return tuple(out)


def _metric_fact(name: str, m: object) -> FinancialMetricFact:
    if not isinstance(m, EvidenceMetric):
        _fail(f"metrics[{name!r}] 必須是 EvidenceMetric，收到 {type(m).__name__}")
    if m.name != name:
        _fail(f"metrics[{name!r}].name 不一致：{m.name!r}")
    status = _plain_str(m.status, f"metrics[{name!r}].status")
    if status not in METRIC_STATE:
        _fail(f"metrics[{name!r}].status 不合法：{status!r}")
    state = METRIC_STATE[status]
    reason: str | None
    if status == STATUS_OK:
        if not _is_real_float(m.value) or not math.isfinite(m.value) or m.reason_code is not None:
            _fail(f"metrics[{name!r}]：ok 必須有限 float value 且無 reason_code")
        value: float | None = _pos_zero(float.__float__(m.value))
        reason = None
    else:
        if m.value is not None:
            _fail(f"metrics[{name!r}]：非 ok（{status}）不得有 value（缺值 ≠ 數字）")
        if not _is_nonempty_str(m.reason_code):
            _fail(f"metrics[{name!r}]：非 ok 必須帶 reason_code")
        reason = _plain_str(m.reason_code, f"metrics[{name!r}].reason_code")
        if reason not in REASON_CODES:
            _fail(f"metrics[{name!r}]：reason_code 不在 REASON_CODES：{reason!r}")
        value = None
    raw_inputs = m.inputs
    if isinstance(raw_inputs, (str, bytes)):
        _fail(f"metrics[{name!r}].inputs 必須是 tuple[str, ...]")
    inputs = tuple(_plain_str(i, f"metrics[{name!r}].inputs 元素") for i in raw_inputs)
    return FinancialMetricFact(
        name=name, state=state, value=value,
        unit_label=_plain_str(m.unit_label, f"metrics[{name!r}].unit_label"),
        reason_code=reason,
        formula_id=_plain_str(m.formula_id, f"metrics[{name!r}].formula_id"),
        inputs=inputs)


def _metric_facts(metrics: object) -> tuple[FinancialMetricFact, ...]:
    """鍵集合與**順序**恰等於 METRIC_NAMES；輸出依 METRIC_NAMES 順序。"""
    if not isinstance(metrics, _AbcMapping):
        _fail(f"evidence.metrics 必須是 Mapping，收到 {type(metrics).__name__}")
    keys = list(metrics)
    if keys != list(METRIC_NAMES):
        _fail(f"evidence.metrics 鍵與順序必須恰等於 METRIC_NAMES（收到 {[str(k) for k in keys]}）")
    return tuple(_metric_fact(n, metrics[n]) for n in METRIC_NAMES)


def _limitations(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, (tuple, list)) or not all(isinstance(s, str) for s in raw):
        _fail("evidence.limitations 必須是 tuple[str, ...]")
    return tuple(str.__str__(x) for x in raw)


# ── 入口 ─────────────────────────────────────────────────────────────

def build_financial_evidence_fact(adapted: AdaptedEvidence) -> FinancialEvidenceFact:
    """``AdaptedEvidence`` → ``FinancialEvidenceFact``。純函式、不改輸入、不讀時鐘。

    Raises:
        FinancialEvidenceFactError: 任何成對不變量被違反（見模組 docstring）。
            其他例外一律收斂成此例外（fail closed），不外洩 KeyError 等。
    """
    try:
        return _build(adapted)
    except FinancialEvidenceFactError:
        raise
    except Exception as exc:                                  # noqa: BLE001 — 一律 fail closed
        raise FinancialEvidenceFactError(
            f"讀取 AdaptedEvidence 時丟出非預期例外（{type(exc).__name__}）") from None


def _build(adapted: object) -> FinancialEvidenceFact:
    if not isinstance(adapted, AdaptedEvidence):
        _fail(f"adapted 必須是 AdaptedEvidence，收到 {type(adapted).__name__}")
    evidence = adapted.evidence
    if not isinstance(evidence, FinancialEvidence):
        _fail(f"adapted.evidence 必須是 FinancialEvidence，收到 {type(evidence).__name__}")
    currency = _check_currency(adapted.currency)
    _check_input_issues(evidence)
    period_end, published_at, fetched_at = _check_times(evidence)
    pit_status = _check_pit(evidence)
    source, unit, basis, company_type = _check_labels(evidence)
    values = _normalize_items(evidence.items)
    gap_by_item = _pair_gaps(values, adapted.gaps)
    items = _item_facts(values, gap_by_item)
    metrics = _metric_facts(evidence.metrics)
    limitations = _limitations(evidence.limitations)
    return FinancialEvidenceFact(
        period_end=period_end, published_at=published_at, fetched_at=fetched_at,
        source=source, unit=unit, basis=basis, company_type=company_type,
        pit_status=pit_status, currency=currency,
        items=items, metrics=metrics, limitations=limitations)


# ═══════════════════════════════════════════════════════════════════
# 新鮮度判定（獨立純函式；不回寫 fact；0 caller；不得接 UI 直到另案核准）
# ═══════════════════════════════════════════════════════════════════

#: 新鮮度判定結果的狀態機器碼（⛔ 不是使用者文案；也**不是** ``FieldState``）。
FRESHNESS_CURRENT = "current"      # periods_behind ≤ 0：就是（或比）預期最新一季（含緩衝）
FRESHNESS_BEHIND = "behind"        # periods_behind ≥ 1：落後預期最新季至少一個發布期
FRESHNESS_UNKNOWN = "unknown"      # 判不出來（未知 ≠ 新鮮）
FRESHNESS_STATUSES = (FRESHNESS_CURRENT, FRESHNESS_BEHIND, FRESHNESS_UNKNOWN)

#: ``unknown`` 的原因機器碼（皆非使用者文案）。
FRESHNESS_REASON_NOT_QUARTER_END = "period_end_not_calendar_quarter_end"
FRESHNESS_REASON_AFTER_TODAY = "period_end_after_today"
FRESHNESS_REASON_UNDETERMINABLE = "staleness_undeterminable"
FRESHNESS_REASON_CODES = (
    FRESHNESS_REASON_NOT_QUARTER_END,
    FRESHNESS_REASON_AFTER_TODAY,
    FRESHNESS_REASON_UNDETERMINABLE,
)


def _is_calendar_quarter_end(d: _dt.date) -> bool:
    """``d`` 是否恰為日曆季末日（3/31、6/30、9/30、12/31）。

    **只用 ``shared.staleness`` 的公開 API 組合判斷，不在本檔另寫季末日常數**：
    ``quarterly_publication_due(d)`` 取 ``d`` 所屬季的法定截止日，``expected_latest_data_quarter``
    在該截止日（grace=0）回傳的就是該季的**標準季末日**；``d`` 必須恰等於它才算季末。
    """
    due = quarterly_publication_due(d)
    if due is None:
        return False
    return expected_latest_data_quarter(today=due, grace_days=0) == d


def _parse_iso_date(x: object, what: str) -> _dt.date:
    """嚴格 ISO ``YYYY-MM-DD`` 字串 → 純 date（來回必須逐字相同）；否則 raise。"""
    if not _is_nonempty_str(x):
        _fail(f"{what} 必須是非空 ISO 日期字串，收到 {x!r}")
    s = _plain_str(x, what)
    try:
        d = _dt.date.fromisoformat(s)
    except ValueError:
        _fail(f"{what} 不是合法 ISO 日期：{s!r}")
    if _dt.date.isoformat(d) != s:
        _fail(f"{what} 必須是 YYYY-MM-DD 正規 ISO 形式：{s!r}")
    return d


def _is_plain_int(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


@dataclass(frozen=True)
class FinancialFreshnessJudgement:
    """單期財報「是否為預期最新一季」的判定結果（獨立物件，**不回寫** ``FinancialEvidenceFact``）。

    ``status`` 機器碼：``current`` / ``behind`` / ``unknown``。``unknown`` 時 ``periods_behind`` 與
    ``overdue_days`` 皆 None 且 ``reason_code`` 非空；``current`` / ``behind`` 時 ``reason_code`` 為 None、
    ``periods_behind`` 為 int（``current`` ≤ 0、``behind`` ≥ 1）、``overdue_days`` 為 ``≥ 0`` 的 int。
    ``period_end``／``evaluated_on`` 為 ISO 日期字串（``evaluated_on`` = 呼叫端注入的基準日）。
    不含分數、燈號、使用者文案。

    ⚠️ ``current`` 可帶 ``overdue_days > 0``：下一季法定期限已過、但仍在 ``shared.staleness`` 緩衝期內
    （例：``period_end=2025-09-30``、``today=2026-04-05`` → ``current`` / ``periods_behind=0`` /
    ``overdue_days=5``）。**接 UI 的人不得只看 ``status`` 就顯示為「正常」**，須併看 ``overdue_days``。
    ``periods_behind`` 為負＝比預期更新（合法，但可能是 ``period_end`` 填錯），數值原樣回傳。
    """

    period_end: str
    evaluated_on: str
    status: str
    periods_behind: int | None
    overdue_days: int | None
    reason_code: str | None

    def __post_init__(self) -> None:
        pe = _parse_iso_date(self.period_end, "period_end")
        ev = _parse_iso_date(self.evaluated_on, "evaluated_on")
        if not isinstance(self.status, str) or self.status not in FRESHNESS_STATUSES:
            _fail(f"status 不合法：{self.status!r}")
        if self.status == FRESHNESS_UNKNOWN:
            if self.periods_behind is not None or self.overdue_days is not None:
                _fail("unknown 時 periods_behind／overdue_days 必須皆為 None（未知不得帶數字）")
            if not isinstance(self.reason_code, str) or self.reason_code not in FRESHNESS_REASON_CODES:
                _fail(f"unknown 必須帶合法 reason_code，收到 {self.reason_code!r}")
            quarter_end = _is_calendar_quarter_end(pe)
            if (self.reason_code == FRESHNESS_REASON_NOT_QUARTER_END) == quarter_end:
                _fail("reason_code 與 period_end 是否為日曆季末日不一致")
            if (self.reason_code == FRESHNESS_REASON_AFTER_TODAY) != (pe > ev) and quarter_end:
                _fail("reason_code 與 period_end／evaluated_on 先後關係不一致")
            return
        if self.reason_code is not None:
            _fail(f"{self.status} 時 reason_code 必須為 None，收到 {self.reason_code!r}")
        if not _is_plain_int(self.periods_behind):
            _fail(f"{self.status} 時 periods_behind 必須是 int，收到 {self.periods_behind!r}")
        if not _is_plain_int(self.overdue_days) or self.overdue_days < 0:
            _fail(f"{self.status} 時 overdue_days 必須是 >= 0 的 int，收到 {self.overdue_days!r}")
        if self.status == FRESHNESS_CURRENT and self.periods_behind > 0:
            _fail("current 時 periods_behind 必須 <= 0")
        if self.status == FRESHNESS_BEHIND and self.periods_behind < 1:
            _fail("behind 時 periods_behind 必須 >= 1")
        if not _is_calendar_quarter_end(pe) or pe > ev:
            _fail("current／behind 的 period_end 必須是不晚於 evaluated_on 的日曆季末日")


def _unknown(period_end: str, evaluated_on: str, reason: str) -> FinancialFreshnessJudgement:
    return FinancialFreshnessJudgement(
        period_end=period_end, evaluated_on=evaluated_on, status=FRESHNESS_UNKNOWN,
        periods_behind=None, overdue_days=None, reason_code=reason)


def judge_financial_evidence_freshness(
    fact: FinancialEvidenceFact, *, today: _dt.date,
) -> FinancialFreshnessJudgement:
    """判定 ``fact.period_end`` 這一期是否為「今天預期最新一季」。純函式、不改輸入、不讀時鐘。

    ``today`` 必須由呼叫端注入（keyword-only、必填；不接受 datetime／str／None／bool）。
    **全部規則委派 ``shared.staleness``**（``quarterly_release_status`` 等；法定截止日表與緩衝皆在該處），
    本函式不自訂期限、不新增天數常數：

    1. ``period_end`` 不是日曆季末日（3/31、6/30、9/30、12/31）→ ``unknown`` /
       ``period_end_not_calendar_quarter_end``。**不**把它歸併進所屬季判定（那等於讓非季末日冒充季末）。
    2. ``period_end`` 晚於 ``today`` → ``unknown`` / ``period_end_after_today``。
    3. 否則取 ``quarterly_release_status(period_end, today=today)`` 的 ``(periods_behind, overdue_days)``，
       任一為 None → ``unknown`` / ``staleness_undeterminable``；``periods_behind <= 0`` → ``current``，
       ``>= 1`` → ``behind``；數值原樣回傳。

    ⚠️ 語意界線（必讀）：
    - 只用 ``fact.period_end``。**絕不**使用 ``published_at`` / ``pit_status`` 改變結果：``published_at`` 是
      來源**宣告**、非驗證；本判定回答「這是不是預期最新一季」，不是「何時公布」，也**不**宣稱 PIT 已驗證。
    - ``current`` **不是**資料正確、**不是** PIT 已驗證、**不是**投資判斷；``unknown`` **不等於** ``current``。
    - ``current`` 可帶 ``overdue_days > 0``（下一季法定期限已過、仍在 ``shared.staleness`` 緩衝期內；例
      ``period_end=2025-09-30``、``today=2026-04-05`` → ``current`` / ``periods_behind=0`` / ``overdue_days=5``），
      **接 UI 的人不得只看 ``status`` 就顯示為「正常」**；``periods_behind`` 為負＝比預期更新（合法，但可能是
      ``period_end`` 填錯），數值原樣回傳。
    - 本函式目前 0 caller，**不得接 UI**，須另案核准。

    Raises:
        FinancialEvidenceFactError: ``fact`` 非 ``FinancialEvidenceFact``、``today`` 型別不合、
            ``fact.period_end`` 非正規 ISO 日期字串，或 ``shared.staleness`` 丟出非預期例外（fail closed）。
    """
    if not isinstance(fact, FinancialEvidenceFact):
        _fail(f"fact 必須是 FinancialEvidenceFact，收到 {type(fact).__name__}")
    ev = _plain_date(today, "today")
    pe = _parse_iso_date(fact.period_end, "period_end")
    pe_s, ev_s = _dt.date.isoformat(pe), _dt.date.isoformat(ev)
    try:
        if not _is_calendar_quarter_end(pe):
            return _unknown(pe_s, ev_s, FRESHNESS_REASON_NOT_QUARTER_END)
        if pe > ev:
            return _unknown(pe_s, ev_s, FRESHNESS_REASON_AFTER_TODAY)
        behind, overdue = quarterly_release_status(pe, today=ev)
    except FinancialEvidenceFactError:
        raise
    except Exception as exc:                                  # noqa: BLE001 — 一律 fail closed
        raise FinancialEvidenceFactError(
            f"shared.staleness 判定時丟出非預期例外（{type(exc).__name__}）") from None
    if behind is None or overdue is None:
        return _unknown(pe_s, ev_s, FRESHNESS_REASON_UNDETERMINABLE)
    return FinancialFreshnessJudgement(
        period_end=pe_s, evaluated_on=ev_s,
        status=FRESHNESS_CURRENT if behind <= 0 else FRESHNESS_BEHIND,
        periods_behind=behind, overdue_days=overdue, reason_code=None)
