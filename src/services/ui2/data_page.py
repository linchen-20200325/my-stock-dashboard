"""🗂 資料頁 canonical（DEC-146 第一批空殼＋DEC-177「資料新鮮度總覽」首屏方案 C；純函式，無 I/O）。

只有 Real-data 一條軸（No-Fake R23.177：產品沒有任何示意軸；`counts` 必填，沒有計數就沒有資料頁——Fail Loud，不補空殼）。
- 既有內容全是 Capability 軸 `⬜ 尚未提供`（功能尚未接線）：⛔ 來源健康度欄位／retrieved_at／proxy／刷新時間／真登入／Sheet／API／公式；⛔ 補 0。
- **`counts` 由 `real_canonical.freshness_states(snap)` 導出**：第一屏 `context_rows` 四列純文字計數（DEC-177、使用者 2026-11-18 核准方案 C）＋
  Q3=A 文案（與摘要同一個變更上線）。⛔ 本模組不讀 snapshot、不讀時鐘、不新增 fetched_at／published_at、不顯示規則名稱。
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from shared.ui2_contract.pages import P4_DATA, PAGE_LABELS
from shared.ui2_contract.text import (
    ALLOWED_STATUS_PREFIXES, TEXT_MISSING_NOT_READY, TEXT_NOT_EVALUATED, TEXT_NOT_PROVIDED, TEXT_UNAVAILABLE,
)

# ── DEC-177 Q3=A（Real 軸；與總覽同一個變更）──
R_DATA_FIRST_SCREEN = "完整資料健康度尚未開放；本頁先顯示資料新鮮度摘要"
R_DATA_OLD_BLOCK = "完整資料健康度尚未開放；資料日與新鮮度請看『資料新鮮度總覽』"
R_DATA_NEXT_STEP = "完整資料健康度開放後才可查看"
R_DATA_CTA_DISABLED = "完整資料健康度尚未開放"
# ── 四列文案（GPT 定稿 2026-11-18；一字不改）──
FRESHNESS_ROW_LABELS = ("資料新鮮度總覽", "接入狀態", "新鮮度", "其他狀態")
FRESHNESS_DISCLAIMER = "資料日在規則內只表示資料日未超過規則，不是買賣訊號。"
FRESHNESS_UNDETERMINABLE_FMT = "另有 {n} 項判定結果為無法判定，不計入上列"
_L_IN_RULE = "資料日在規則內"
_L_STALE = ALLOWED_STATUS_PREFIXES["stale"][0] + "或可能已過期"      # "⚠ 過期或可能已過期"
_L_MISSING = TEXT_MISSING_NOT_READY                                # "⬜ 資料未備"
_L_UNAVAILABLE = TEXT_UNAVAILABLE + "或資料異常"                   # "🔴 來源目前不可用或資料異常"
_L_NOT_EVALUATED = TEXT_NOT_EVALUATED                              # "⬜ 尚未評估"
_L_NOT_PROVIDED = TEXT_NOT_PROVIDED.removeprefix("⬜ ")            # "尚未提供"（Q2=B；不帶 ⬜）
FRESHNESS_N = 8

# ── 項目狀態（Q5=A；互斥）──
S_IN_RULE = "in_rule"
S_STALE = "stale"
S_MISSING = "missing"
S_UNAVAILABLE = "unavailable"
S_NOT_EVALUATED = "not_evaluated"
S_UNDETERMINABLE = "undeterminable"
ITEM_STATES = frozenset({S_IN_RULE, S_STALE, S_MISSING, S_UNAVAILABLE, S_NOT_EVALUATED, S_UNDETERMINABLE})

#: 固定清單 8 項（DEC-177；順序＝線框 §1.2）：(項目 key, 已接入畫面的事實 key；None＝尚未接入)。
#: ⛔ 台股卡與日 K 不算兩個 dataset（K 線屬 `twii`）。接入新項目＝改這裡＋`freshness_states` 同步（`counts_from_states` 雙向驗證）。
FRESHNESS_ITEMS: tuple[tuple[str, str | None], ...] = (
    ("twii", "twii"), ("foreign_flow", None), ("margin", None), ("m1b_m2", None),
    ("pmi", None), ("sector_flow", None), ("regime", "regime"), ("fundamental", None),
)
WIRED_ITEM_KEYS = frozenset(k for k, fact in FRESHNESS_ITEMS if fact is not None)

# ── W3-P1：預設收合 L2「各項明細」（#1199 comment 7025346343；名稱出自線框 §1.2／DEC-177，字面不改）──
ITEMS_SECTION_KEY = "data_freshness_items"
ITEMS_SECTION_TITLE = "各項明細"
FRESHNESS_ITEM_LABELS: dict[str, str] = {
    "twii": "台股加權指數", "foreign_flow": "外資買賣超", "margin": "融資餘額", "m1b_m2": "M1B／M2",
    "pmi": "台灣 PMI", "sector_flow": "板塊資金流", "regime": "市場位階", "fundamental": "基本面季報",
}
# 明細列用的既有狀態字句（非新字串：全部是上方首屏計數列已在用的既有常數）。
ITEM_TEXT_IN_RULE = _L_IN_RULE                       # 資料日在規則內
ITEM_TEXT_STALE = _L_STALE                           # ⚠ 過期或可能已過期
ITEM_TEXT_UNAVAILABLE = _L_UNAVAILABLE               # 🔴 來源目前不可用或資料異常
ITEM_ASOF_FMT = "資料日 {as_of}"
ITEM_TEXT_NOT_PROVIDED = TEXT_NOT_PROVIDED           # ⬜ 尚未提供（既有 capability 字樣；R1 篩選選項用）


def field_is_not_provided(field) -> bool:
    """明細列是否為 capability「尚未提供」（capability marker 只准在本檔判斷；R1 篩選模組透過此函式取用）。"""
    from shared.ui2_contract.models import CapabilityState
    return field.capability is CapabilityState.NOT_PROVIDED


@dataclass(frozen=True)
class FreshnessCounts:
    total: int
    wired: int
    in_rule: int
    stale: int
    missing: int
    unavailable: int
    not_evaluated: int
    undeterminable: int

    def __post_init__(self) -> None:
        vals = (self.total, self.wired, self.in_rule, self.stale, self.missing, self.unavailable,
                self.not_evaluated, self.undeterminable)
        if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in vals):
            raise ValueError(f"FreshnessCounts 欄位必須是非負整數：{vals!r}")
        if self.wired > self.total:
            raise ValueError(f"已接入 {self.wired} 項 > 固定清單 {self.total} 項")
        if sum(vals[2:]) != self.wired:
            raise ValueError("狀態計數（含無法判定）加總必須等於已接入項數（⛔ 未接入項目不計入任何狀態）")

    @property
    def not_provided(self) -> int:
        return self.total - self.wired


def counts_from_states(states: Mapping[str, str]) -> FreshnessCounts:
    """已接入項目的狀態 → 計數。`states` 的 key 必須**恰好**等於 `WIRED_ITEM_KEYS`、值必屬 `ITEM_STATES`（否則 raise；
    ⛔ 默默漏算或把未接入項目算進狀態）。N／K 皆由 `FRESHNESS_ITEMS` 導出，⛔ 硬寫。"""
    if set(states) != set(WIRED_ITEM_KEYS):
        raise ValueError(f"狀態項目必須恰為已接入項目 {sorted(WIRED_ITEM_KEYS)}，收到 {sorted(states)}")
    bad = {k: v for k, v in states.items() if v not in ITEM_STATES}
    if bad:
        raise ValueError(f"未知項目狀態：{bad!r}")
    n = lambda s: sum(1 for v in states.values() if v == s)  # noqa: E731
    return FreshnessCounts(total=len(FRESHNESS_ITEMS), wired=len(WIRED_ITEM_KEYS), in_rule=n(S_IN_RULE),
                           stale=n(S_STALE), missing=n(S_MISSING), unavailable=n(S_UNAVAILABLE),
                           not_evaluated=n(S_NOT_EVALUATED), undeterminable=n(S_UNDETERMINABLE))


# ── R7-U1（客戶裁示 X；#1199 本批核准）：外觀偏好／通知偏好集中在 🗂（👤 同名兩欄於畫面層隱藏，VM 不動）──
SETTINGS_SECTION_KEY = "settings"
SETTINGS_SECTION_TITLE = "一般設定"
SETTINGS_KEY_DISPLAY = "display"          # 與 👤 canonical 同一欄位識別鍵（同源 parity 以 key 為準，不以 label）
SETTINGS_KEY_NOTIFY = "notify"
SETTINGS_LABEL_DISPLAY = "外觀偏好"
SETTINGS_LABEL_NOTIFY = "通知偏好"
#: 外觀偏好的**說明句屬畫面層靜態說明（不是資料值）**：VM 欄位仍是 NOT_PROVIDED（沒有資料層的值；No-Fake：未接線欄位不帶資料），
#: 由 `src/ui2/views/data.py` 以同名 label 在畫面層改畫這句。實際存在的控制：暗色＝頁面上方開關（桌機、手機皆有）；
#: 收合導覽＝僅桌機左欄（手機為頂端五格、無收合）。字樣屬草稿，須 Copy Gate。
SETTINGS_DISPLAY_TEXT = "暗色：頁面上方開關（桌機、手機皆可）；導覽收合：僅桌機，於左側導覽區調整"
SETTINGS_DISPLAY_REASON = "此項目尚未開放資料層設定"   # VM 內的 NOT_PROVIDED 說明（畫面層以上句取代呈現）
SETTINGS_NOTIFY_REASON = "此項目尚未開放"


def _np(key: str, label: str, reason: str) -> dict:
    return {"key": key, "label": label, "value": None, "state": "not_provided", "sub_reason": TEXT_NOT_PROVIDED,
            "reason": reason, "fixed": True, "as_of": None, "source": None}


def _count_row(key: str, label: str, value: str, detail: str | None = None) -> dict:
    """純文字計數列（資料語意 OK 態；⛔ 帶 as_of／source／規則名／抓取·發布時間）。"""
    return {"key": key, "label": label, "value": value, "state": None, "reason": detail, "as_of": None, "source": None}


def freshness_rows(c: FreshnessCounts) -> list[dict]:
    """第一屏 `context_rows` 的四列（固定順序；⛔ 第五列）。免責句在第 4 列 detail；n>0 才在其後另加一句。"""
    detail = FRESHNESS_DISCLAIMER
    if c.undeterminable:
        detail += "　" + FRESHNESS_UNDETERMINABLE_FMT.format(n=c.undeterminable)
    l0, l1, l2, l3 = FRESHNESS_ROW_LABELS
    return [
        _count_row("fresh_total", l0, f"固定清單 {c.total} 項"),
        _count_row("fresh_wired", l1, f"已接入畫面 {c.wired} 項｜{_L_NOT_PROVIDED} {c.not_provided} 項"),
        _count_row("fresh_a", l2, f"{_L_IN_RULE} {c.in_rule} 項｜{_L_STALE} {c.stale} 項｜{_L_MISSING} {c.missing} 項"),
        _count_row("fresh_b", l3, f"{_L_UNAVAILABLE} {c.unavailable} 項｜{_L_NOT_EVALUATED} {c.not_evaluated} 項", detail),
    ]


def item_not_provided_spec(key: str) -> dict:
    """未接入項目的明細列：既有 capability `⬜ 尚未提供`＋既有說明句；⛔ 值／來源／資料日；⛔ 當成失敗。"""
    return _np(f"item_{key}", FRESHNESS_ITEM_LABELS[key], R_DATA_NEXT_STEP)


def item_detail_specs(wired: Mapping[str, Mapping]) -> list[dict]:
    """八項固定順序的明細列 spec。`wired` 的 key 必須恰等於 `WIRED_ITEM_KEYS`（已接入項目的列由 L3 轉述 spec 產生）；
    其餘項目一律 `item_not_provided_spec`。⛔ 重排、⛔ 增減。"""
    if set(wired) != set(WIRED_ITEM_KEYS):
        raise ValueError(f"明細列必須恰為已接入項目 {sorted(WIRED_ITEM_KEYS)}，收到 {sorted(wired)}")
    out = []
    for key, fact in FRESHNESS_ITEMS:
        if fact is None:
            out.append(item_not_provided_spec(key))
        else:
            spec = dict(wired[key])
            if spec.get("label") != FRESHNESS_ITEM_LABELS[key]:
                raise ValueError(f"明細列名稱不符：{spec.get('label')!r}")
            out.append(spec)
    return out


def data_page_canonical(counts: FreshnessCounts, items: list[dict] | None = None) -> dict:
    """Real 資料頁 canonical。`counts`（必填）＝由 snapshot 導出的新鮮度計數；沒有計數就不能產生這一頁（無預設空殼）。
    `items`（W3-P1）＝`item_detail_specs` 的八列，成為預設收合 L2「各項明細」區塊。"""
    if counts is None:
        raise ValueError("資料頁必須帶 Real 新鮮度計數（counts=None 沒有對應畫面；不補空殼）")
    if items is not None and [i["label"] for i in items] != [FRESHNESS_ITEM_LABELS[k] for k, _ in FRESHNESS_ITEMS]:
        raise ValueError("各項明細必須是八項固定順序")
    sections = [
        {"key": "data_overview", "title": "資料來源與連線", "level": "L1", "fields": [
            _np("src_health", "來源健康度", R_DATA_OLD_BLOCK),
            _np("data_asof", "資料日", R_DATA_OLD_BLOCK),
            _np("active_sheet", "Active Sheet 連線", "登入與 Sheet 尚未開放")]},
        {"key": SETTINGS_SECTION_KEY, "title": SETTINGS_SECTION_TITLE, "level": "L1", "fields": [
            _np(SETTINGS_KEY_DISPLAY, SETTINGS_LABEL_DISPLAY, SETTINGS_DISPLAY_REASON),
            _np(SETTINGS_KEY_NOTIFY, SETTINGS_LABEL_NOTIFY, SETTINGS_NOTIFY_REASON)]},
    ]
    if items is not None:
        sections.append({"key": ITEMS_SECTION_KEY, "title": ITEMS_SECTION_TITLE, "level": "L2", "fields": list(items)})
    return {
        "page": P4_DATA, "title": PAGE_LABELS[P4_DATA],
        "current_state": _np("data_state", "資料健康度", R_DATA_FIRST_SCREEN),
        "context_rows": freshness_rows(counts),
        "action_needed": _np("data_action", "是否需要行動", "本頁不產生持股動作；動作權威＝💼 持股"),
        "next_step": _np("data_next", "下一步", R_DATA_NEXT_STEP),
        "cta": {"label": "查看資料健康度", "disabled_reason": R_DATA_CTA_DISABLED},
        "cards": [],
        "sections": sections,
    }
