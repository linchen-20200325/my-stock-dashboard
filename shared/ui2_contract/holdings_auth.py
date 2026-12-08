"""個人持股唯讀接入 —— 授權軸 View Model 契約（L0）。

⛔ 零 I/O、零 streamlit、不依賴 L1+、**不含任何 token／secret 欄位**（型別層面就放不進去）。
本檔只描述「授權進行到哪一步」與「讀回了哪些列」，不含取數、不含網路、不含投資語意。

軸的定位（DEC-124 三軸之外的**另一條授權軸**，不是第六個資料語意態）
==================================================================
`HoldingsAuthState` 描述的是「這個瀏覽器工作階段與持股 Sheet 的授權關係」，
**不是**資料語意（`FieldState`）、也不是判定結果（`JudgementState`）、也不是 capability（`CapabilityState`）。
畫面外露字樣一律**借用既有字樣表**，不另立新的資料語意字樣：

| 授權態        | 畫面字樣（既有）                      |
|---------------|--------------------------------------|
| 未設定        | **不外露新字樣**（呼叫端沿用現行畫面，逐位元不變；本檔刻意不碰 capability 字樣） |
| 未登入／授權中／失效 | `T.TEXT_MISSING_NOT_FETCHED`   |
| 錯誤（含讀取失敗） | `T.TEXT_UNAVAILABLE` ＋ 原因類別   |
| 已授權、0 列  | `T.TEXT_MISSING_NOT_READY`（⛔ 不寫「0 檔」「沒有持股」） |
| 已授權、有列  | 無狀態字樣（值由呼叫端依 OK 態呈現）   |

⚠️ **DRAFT_* 字樣**：下方 21 項 `DRAFT_*` 常數（`DRAFT_TEXTS`）：其中 19 項已由 GPT 產品總管 c7428458251 §B 核准（2026-12-05）；
另 2 項（Q3 全部格式不符、Q6 沒讀到可顯示資料）出處＝GPT c7479834491 Q3／Q6 已核原句＋客戶 c7498997731（方案 X，僅 S1），不屬 c7428458251 §B。
常數名保留 `DRAFT_` 前綴，只因改名牽動多處 caller 與守衛；凍結測試見 `tests/test_p3_holdings_copy_frozen.py`
（改字樣須重新取得核准，不得只改測試）。預設流程（沒有授權介入、`holdings=None`）**不顯示**任何 `DRAFT_*`。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

from shared.ui2_contract import holdings_reasons as P   # 原因碼 SSOT（不含 oauth 字樣；見該檔說明）
from shared.ui2_contract import text as T


class HoldingsAuthState(str, Enum):
    """授權軸（不是資料語意態；見模組說明）。"""

    UNCONFIGURED = "unconfigured"   # 旗標關／secrets 缺／設定不合法 → 呼叫端沿用現行畫面
    LOGGED_OUT = "logged_out"       # 已設定、尚未登入（或已登出）
    AUTHORIZING = "authorizing"     # 已按登入、等 Google 回呼
    AUTHORIZED = "authorized"       # 授權通過（scope／aud／iss／email_verified／擁有者皆驗過）
    EXPIRED = "expired"             # token 到期或 401 → 重新登入即可
    ERROR = "error"                 # 授權或讀取失敗（含非擁有者）


#: 不得帶任何持股列的授權態。
_STATES_WITHOUT_ROWS = frozenset(HoldingsAuthState) - {HoldingsAuthState.AUTHORIZED}


# ════════════════════════════════════════════════════════════════════
# DRAFT 字樣（⛔ 未經客戶審核；PR 描述須列出待審）
# ════════════════════════════════════════════════════════════════════
DRAFT_TEXT_RELOGIN = "請重新登入"
DRAFT_TEXT_NOT_OWNER = "此帳號非指定擁有者"
DRAFT_LABEL_LOGIN = "登入以讀取個人持股"
DRAFT_LABEL_LOGOUT = "登出"
DRAFT_LABEL_RELOAD = "重新讀取"
DRAFT_CATEGORY_DENIED = "授權被拒絕或已取消"
DRAFT_CATEGORY_SECURITY = "安全檢查未通過"
DRAFT_CATEGORY_PERMISSION = "沒有讀取權限"
DRAFT_CATEGORY_NOT_FOUND = "找不到指定的試算表或分頁"
DRAFT_CATEGORY_RATE_LIMIT = "請求過於頻繁，請稍後再試"
DRAFT_CATEGORY_NETWORK = "網路或上游服務異常"
DRAFT_CATEGORY_SCHEMA = "表頭與預期不符"
DRAFT_CATEGORY_OTHER = "讀取失敗"
# ── Phase 2 追加（已授權態的呈現；同樣未經客戶審核；純追加，Phase 1 既有常數與函式行為一字未動）──
DRAFT_TEXT_CONNECTED_READONLY = "已連線（唯讀）"
DRAFT_TEXT_ROWS_DROPPED = "部分資料列格式不合，未顯示"
# ── R7-ES-S1 追加（客戶方案 X，#1199 c7498997731；文案＝GPT c7479834491 Q3／Q6 已核原句，逐字）──
#: Q3：已授權、讀到資料列但**全部**格式不符。N＝已讀資料列數（`rows_seen`），不是持股檔數（Q9）。
DRAFT_TEXT_ALL_ROWS_INVALID = "已讀到{n}列資料，但全部格式不符，未顯示（不代表沒有持股）"
#: Q6：沒有可靠列數可述、或沒有任何可顯示的列時的保守句（不稱確證空、不帶數字）。
DRAFT_TEXT_NO_DISPLAYABLE_ROWS = "目前未讀到可顯示的持股資料"
# ── 持股列文字的模板片段（P3 QA M2：原本寫在 VM 內的字面值，文字一字未改，只是常數化並納入待審清單）──
# 組合方式：`<ticker>` + OPEN + `<lots>` + SEP + `<avg_price>` + CLOSE，列與列之間用 JOIN。
# 例：`2330（lots 3、avg_price 600.5）；0050（lots ⬜ 資料未備、avg_price 150）`
DRAFT_TEXT_ROW_LOTS_OPEN = "（lots "
DRAFT_TEXT_ROW_AVG_PRICE_SEP = "、avg_price "
DRAFT_TEXT_ROW_CLOSE = "）"
DRAFT_TEXT_ROW_JOIN = "；"

#: 全部 DRAFT 字樣（守衛釘住「新增字樣只能是 DRAFT 常數」；PR 描述的待審清單即此表）。
DRAFT_TEXTS: tuple[str, ...] = (
    DRAFT_TEXT_RELOGIN, DRAFT_TEXT_NOT_OWNER, DRAFT_LABEL_LOGIN, DRAFT_LABEL_LOGOUT, DRAFT_LABEL_RELOAD,
    DRAFT_CATEGORY_DENIED, DRAFT_CATEGORY_SECURITY, DRAFT_CATEGORY_PERMISSION, DRAFT_CATEGORY_NOT_FOUND,
    DRAFT_CATEGORY_RATE_LIMIT, DRAFT_CATEGORY_NETWORK, DRAFT_CATEGORY_SCHEMA, DRAFT_CATEGORY_OTHER,
    DRAFT_TEXT_CONNECTED_READONLY, DRAFT_TEXT_ROWS_DROPPED,
    DRAFT_TEXT_ROW_LOTS_OPEN, DRAFT_TEXT_ROW_AVG_PRICE_SEP, DRAFT_TEXT_ROW_CLOSE, DRAFT_TEXT_ROW_JOIN,
    DRAFT_TEXT_ALL_ROWS_INVALID, DRAFT_TEXT_NO_DISPLAYABLE_ROWS,
)

#: 原因碼 → 原因類別字樣（DRAFT）。沒列到的原因一律 `DRAFT_CATEGORY_OTHER`（⛔ 不猜）。
_CATEGORY_BY_REASON: dict[str, str] = {
    P.REASON_CALLBACK_ERROR: DRAFT_CATEGORY_DENIED,
    P.REASON_CSRF_REJECTED: DRAFT_CATEGORY_SECURITY,
    P.REASON_NO_BROWSER_BINDING: DRAFT_CATEGORY_SECURITY,
    P.REASON_SCOPE_MISMATCH: DRAFT_CATEGORY_SECURITY,
    P.REASON_UNEXPECTED_GRANT: DRAFT_CATEGORY_SECURITY,
    P.REASON_ID_TOKEN_INVALID: DRAFT_CATEGORY_SECURITY,
    P.REASON_NOT_OWNER: DRAFT_TEXT_NOT_OWNER,
    P.REASON_HTTP_403: DRAFT_CATEGORY_PERMISSION,
    P.REASON_HTTP_404: DRAFT_CATEGORY_NOT_FOUND,
    P.REASON_HTTP_429: DRAFT_CATEGORY_RATE_LIMIT,
    P.REASON_HTTP_5XX: DRAFT_CATEGORY_NETWORK,
    P.REASON_NETWORK: DRAFT_CATEGORY_NETWORK,
    P.REASON_HEADER_MISMATCH: DRAFT_CATEGORY_SCHEMA,
}


def category_text_for_reason(reason_code: "str | None") -> str:
    """原因碼 → 原因類別字樣（DRAFT）。未知／None → `DRAFT_CATEGORY_OTHER`。"""
    return _CATEGORY_BY_REASON.get(reason_code or "", DRAFT_CATEGORY_OTHER)


# ════════════════════════════════════════════════════════════════════
# 凍結 View（無 token 欄位）
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class HoldingsAuthView:
    """授權狀態快照。`reason_code` 只放 `shared.sheet_readonly_oauth_policy` 的原因碼（⛔ 不放任何值）。"""

    state: HoldingsAuthState
    reason_code: "str | None" = None

    def __post_init__(self) -> None:
        if not isinstance(self.state, HoldingsAuthState):
            raise TypeError("HoldingsAuthView.state 必須是 HoldingsAuthState")
        if self.reason_code is not None and self.reason_code not in P.ALL_REASONS:
            raise ValueError("HoldingsAuthView.reason_code 不是已知原因碼")
        if self.state in (HoldingsAuthState.ERROR, HoldingsAuthState.EXPIRED) and self.reason_code is None:
            raise ValueError("ERROR／EXPIRED 態必須帶原因碼（⛔ 不外露無原因的失敗）")
        if self.state is HoldingsAuthState.AUTHORIZED and self.reason_code is not None:
            raise ValueError("AUTHORIZED 態不得帶原因碼")


@dataclass(frozen=True)
class HoldingRowView:
    """一列持股。缺值＝None（⛔ 不是 0）；有值必為有限正數。"""

    ticker: str
    lots: "float | None" = None
    avg_price: "float | None" = None

    def __post_init__(self) -> None:
        if not isinstance(self.ticker, str) or not self.ticker.strip():
            raise ValueError("HoldingRowView.ticker 不可為空")
        for label, v in (("lots", self.lots), ("avg_price", self.avg_price)):
            if v is None:
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
                raise ValueError(f"HoldingRowView.{label} 缺值請用 None；有值必須是有限正數")


@dataclass(frozen=True)
class HoldingsReadView:
    """授權狀態＋讀回的列。非 AUTHORIZED 態一律不得帶任何列、也不得帶列數統計（未登入不出現值）。

    `rows_seen`＝Sheet 資料區非空白列數；`rows_dropped`＝其中被丟棄的列數（⛔ 不靜默：丟了就要看得到）。
    `read_at`＝讀取當下的 UTC ISO 字串，由呼叫端傳入（本層不讀時鐘）。
    """

    auth: HoldingsAuthView
    rows: "tuple[HoldingRowView, ...]" = ()
    rows_seen: int = 0
    rows_dropped: int = 0
    read_at: "str | None" = None

    def __post_init__(self) -> None:
        if not isinstance(self.auth, HoldingsAuthView):
            raise TypeError("HoldingsReadView.auth 必須是 HoldingsAuthView")
        if not isinstance(self.rows, tuple) or not all(isinstance(r, HoldingRowView) for r in self.rows):
            raise TypeError("HoldingsReadView.rows 必須是 HoldingRowView 的 tuple")
        if self.auth.state in _STATES_WITHOUT_ROWS:
            if self.rows or self.rows_seen or self.rows_dropped or self.read_at is not None:
                raise ValueError("非 AUTHORIZED 態不得帶列、列數或讀取時間")
            return
        if self.rows_seen < 0 or self.rows_dropped < 0 or self.rows_seen != len(self.rows) + self.rows_dropped:
            raise ValueError("rows_seen 必須等於 保留列數 ＋ rows_dropped（且皆非負）")


# ════════════════════════════════════════════════════════════════════
# 字樣選擇（純函式；借用既有字樣表）
# ════════════════════════════════════════════════════════════════════
def holdings_status_text(view: HoldingsReadView) -> "str | None":
    """該授權／讀取結果對應的**既有**狀態字樣；回 None ＝「不外露新字樣」。

    - UNCONFIGURED → None：呼叫端沿用現行畫面（逐位元不變）。本檔**刻意不引用** capability 字樣。
    - AUTHORIZED 且有列 → None：值由呼叫端依 OK 態呈現。
    """
    state = view.auth.state
    if state is HoldingsAuthState.UNCONFIGURED:
        return None
    if state in (HoldingsAuthState.LOGGED_OUT, HoldingsAuthState.AUTHORIZING, HoldingsAuthState.EXPIRED):
        return T.TEXT_MISSING_NOT_FETCHED
    if state is HoldingsAuthState.ERROR:
        return f"{T.TEXT_UNAVAILABLE}：{category_text_for_reason(view.auth.reason_code)}"
    # AUTHORIZED
    return None if view.rows else T.TEXT_MISSING_NOT_READY


def holdings_detail_text(view: HoldingsReadView) -> "str | None":
    """補充說明（DRAFT）。只有「失效」需要提示重新登入；其餘 None。"""
    if view.auth.state is HoldingsAuthState.EXPIRED:
        return DRAFT_TEXT_RELOGIN
    return None


def holdings_empty_state_text(view: HoldingsReadView) -> "str | None":
    """已授權、**沒有任何可顯示列**時的說明句（R7-ES-S1；三種情況分開）：

    - **全部資料列格式不符**（`rows_seen == rows_dropped > 0`，N 取自經 `HoldingsReadView` 驗證過的 `rows_seen`）→ Q3「已讀到N列資料，但全部格式不符，未顯示（不代表沒有持股）」。
    - **沒讀到可顯示的資料**（`rows_seen == 0`；或列數無法證明可靠）→ Q6「目前未讀到可顯示的持股資料」（⛔ 不稱確證空、⛔ 不帶數字、⛔ 不填 0）。
    - **未取得資料**（未登入／授權中／失效／錯誤）→ None（沿用既有「⬜ 資料未取得」／「來源目前不可用」；不在本函式）。
    - 有可顯示列、或非 AUTHORIZED → None。
    """
    if view.auth.state is not HoldingsAuthState.AUTHORIZED or view.rows:
        return None
    n, dropped = view.rows_seen, view.rows_dropped
    reliable = (isinstance(n, int) and not isinstance(n, bool) and isinstance(dropped, int)
                and not isinstance(dropped, bool) and n > 0 and dropped == n)
    if reliable:
        return DRAFT_TEXT_ALL_ROWS_INVALID.format(n=n)
    return DRAFT_TEXT_NO_DISPLAYABLE_ROWS
