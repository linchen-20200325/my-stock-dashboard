"""個人持股唯讀接入 —— 「讀取結局」詞彙 SSOT（L0；Phase 3）。

為什麼要有這份詞彙（資訊保留，不是畫面）
======================================
#1312 契約 §4 規定持股健檢 Lens 將來要經 OneBrain 持股讀取快照（見該契約）取輸入；
快照需要「這次讀取到底是哪一種結局」。授權軸（`HoldingsAuthState`）與原因碼（`holdings_reasons`）只回答「授權進行到哪」「哪一類失敗」，
**不等於**資料層的讀取分類。P3 現在不保留的資訊日後拿不回來，所以每次讀取都記一個**結局**，詞彙與資料層
`gsheet_portfolio` 的 `READ_*`／`READ_ERROR_*`／`TALLY_NOT_SELECTED` **字串值一一對得上、不得更粗**
（login／permission／not_found／quota／network／schema 不得合併；「未設定」與「其他」分開；「整張空表」與「ok 但 0 列」分開記錄）。
⚠️ 唯一的字面差異：資料層「分頁不存在」那一類，本檔詞彙叫 `tab_missing`（既有 L0 守衛 `test_ui2_batch3` 不准這個目錄的識別字帶有
某些資料層字樣；語意一對一、不更粗）。資料層與 adapter 側的對應名稱**只出現在測試**，由測試表逐值對映。
⚠️ 一致性由測試逐值比對（`tests/test_p3_holdings_outcome_vs_adapter.py` 的詞彙漂移守衛），漂移即紅。

⛔ 本檔**只是詞彙**：不上畫面、不產生任何使用者可見字樣（所以沒有 `DRAFT_*`）；零 I/O、零 streamlit、不 import L1+、不 import adapter。

各結局的意義（與資料層對照）
----------------------------
| 結局 | 資料層對照 | P3 是否產生 |
|---|---|---|
| `ok` | `READ_OK`（含「只有表頭、0 資料列」；由計數 `raw == 0` 區分） | 是 |
| `empty` | `READ_EMPTY`：整張表空（連表頭都沒有） | 是（與 `ok` 的 0 列**分開記錄**；⛔ 暫不對到 adapter 的 `status_empty` 或 `zero_rows`——契約 §C-1 待裁示） |
| `not_selected` | `TALLY_NOT_SELECTED` | **否**：P3 沒有「選定組合名」概念（不憑空新增；列為未解） |
| `tab_missing` | 資料層「分頁不存在」類（讀取不建分頁；對映表在測試） | **否**：Sheets values API 對不存在的分頁回 400，P3 無從與其他 400 區分（⛔ 不猜）→ 落 `other` |
| `schema_mismatch` | `READ_SCHEMA_MISMATCH` | 是（表頭不符；走「狀態」路徑，同資料層 tally 路徑） |
| `not_configured` | `READ_NOT_CONFIGURED`（未設 Sheet ID）→ 與 `other` **分開** | 是（旗標關／區段缺／設定不合法） |
| `login_required` | `READ_ERROR_LOGIN_REQUIRED` | 是（含 401、token 到期＝「token 失效」、尚未登入）。P3 不用 refresh token，故沒有「refresh 失敗」這一類 |
| `permission_denied` | `READ_ERROR_PERMISSION_DENIED`（403） | 是 |
| `sheet_not_found` | `READ_ERROR_SHEET_NOT_FOUND`（404） | 是 |
| `quota_exceeded` | `READ_ERROR_QUOTA_EXCEEDED`（429） | 是 |
| `network` | `READ_ERROR_NETWORK` | 是 |
| `other` | `READ_ERROR_OTHER_PREFIX`（`error:<型別>`） | 是（5xx、其他 HTTP、回應格式不合、列數過多、主機不在白名單、L3 兜底的非預期例外） |
| `auth_failed` | （P3 專有；資料層沒有——它只有讀取、沒有授權階段） | 是（授權階段失敗：state／CSRF／scope／id_token…；**沒有發生任何資料讀取**） |
| `not_owner` | （P3 專有） | 是（登入帳號不是指定擁有者；**沒有發生任何資料讀取**） |

⛔ 每個非 `ok`／`empty` 的結局都**沒有**持股列、**沒有**計數（未知不是 0）；任何結局都不產生 `[]` 當成「零持股」。
"""
from __future__ import annotations

from shared.ui2_contract import holdings_reasons as R

OUTCOME_OK = "ok"
OUTCOME_EMPTY = "empty"
OUTCOME_NOT_SELECTED = "not_selected"
OUTCOME_TAB_MISSING = "tab_missing"
OUTCOME_SCHEMA_MISMATCH = "schema_mismatch"
OUTCOME_NOT_CONFIGURED = "not_configured"
OUTCOME_LOGIN_REQUIRED = "login_required"
OUTCOME_PERMISSION_DENIED = "permission_denied"
OUTCOME_SHEET_NOT_FOUND = "sheet_not_found"
OUTCOME_QUOTA_EXCEEDED = "quota_exceeded"
OUTCOME_NETWORK = "network"
OUTCOME_OTHER = "other"
OUTCOME_AUTH_FAILED = "auth_failed"
OUTCOME_NOT_OWNER = "not_owner"

ALL_OUTCOMES: tuple = (
    OUTCOME_OK, OUTCOME_EMPTY, OUTCOME_NOT_SELECTED, OUTCOME_TAB_MISSING, OUTCOME_SCHEMA_MISMATCH,
    OUTCOME_NOT_CONFIGURED, OUTCOME_LOGIN_REQUIRED, OUTCOME_PERMISSION_DENIED, OUTCOME_SHEET_NOT_FOUND,
    OUTCOME_QUOTA_EXCEEDED, OUTCOME_NETWORK, OUTCOME_OTHER, OUTCOME_AUTH_FAILED, OUTCOME_NOT_OWNER,
)

#: 完成了一次資料讀取的結局（只有這兩種可以帶計數；其餘一律沒有計數或只有「未知」計數）。
OUTCOMES_DATA_READ = (OUTCOME_OK, OUTCOME_EMPTY)

#: 詞彙涵蓋、但 P3 現行**不產生**的結局（理由見模組說明表；測試強制「其餘每個結局都有真實產生路徑」）。
OUTCOMES_NOT_PRODUCED: dict = {
    OUTCOME_NOT_SELECTED: "P3 沒有選定組合名的概念（未解：待客戶／總管裁示，⛔ 不憑空新增）",
    OUTCOME_TAB_MISSING: "Sheets values API 對不存在的分頁回 400，與其他 400 無從區分（⛔ 不猜）→ 落 other",
}

#: 原因碼（`holdings_reasons`）→ 讀取結局。**必須涵蓋全部原因碼**（測試強制；新增原因碼卻沒對映＝紅燈）。
OUTCOME_BY_REASON: dict = {
    R.REASON_NOT_CONFIGURED: OUTCOME_NOT_CONFIGURED,
    R.REASON_DISABLED: OUTCOME_NOT_CONFIGURED,
    R.REASON_CONFIG_INVALID: OUTCOME_NOT_CONFIGURED,
    R.REASON_LOGGED_OUT: OUTCOME_LOGIN_REQUIRED,
    R.REASON_TOKEN_EXPIRED: OUTCOME_LOGIN_REQUIRED,        # token 失效（本地到期）→ 須重新登入
    R.REASON_HTTP_401: OUTCOME_LOGIN_REQUIRED,             # 401 → 須重新登入（資料層 classify_read_error 沒有 401 專屬分類，這裡補上）
    R.REASON_NO_BROWSER_BINDING: OUTCOME_AUTH_FAILED,
    R.REASON_CSRF_REJECTED: OUTCOME_AUTH_FAILED,
    R.REASON_CALLBACK_ERROR: OUTCOME_AUTH_FAILED,
    R.REASON_CALLBACK_BAD_PARAMS: OUTCOME_AUTH_FAILED,
    R.REASON_TOKEN_EXCHANGE_FAILED: OUTCOME_AUTH_FAILED,
    R.REASON_TOKEN_RESPONSE_INVALID: OUTCOME_AUTH_FAILED,
    R.REASON_SCOPE_MISMATCH: OUTCOME_AUTH_FAILED,
    R.REASON_UNEXPECTED_GRANT: OUTCOME_AUTH_FAILED,
    R.REASON_ID_TOKEN_INVALID: OUTCOME_AUTH_FAILED,
    R.REASON_NOT_OWNER: OUTCOME_NOT_OWNER,
    R.REASON_HTTP_403: OUTCOME_PERMISSION_DENIED,
    R.REASON_HTTP_404: OUTCOME_SHEET_NOT_FOUND,
    R.REASON_HTTP_429: OUTCOME_QUOTA_EXCEEDED,
    R.REASON_NETWORK: OUTCOME_NETWORK,
    R.REASON_HEADER_MISMATCH: OUTCOME_SCHEMA_MISMATCH,
    R.REASON_HTTP_5XX: OUTCOME_OTHER,
    R.REASON_HTTP_OTHER: OUTCOME_OTHER,
    R.REASON_RESPONSE_INVALID: OUTCOME_OTHER,
    R.REASON_TOO_MANY_ROWS: OUTCOME_OTHER,
    R.REASON_HOST_NOT_ALLOWED: OUTCOME_OTHER,
    R.REASON_UNEXPECTED_ERROR: OUTCOME_OTHER,
}


def outcome_for_reason(reason_code: str) -> str:
    """原因碼 → 讀取結局。未知原因碼 → `ValueError`（⛔ 不猜成 other；新增原因碼必須先在 `OUTCOME_BY_REASON` 登記）。"""
    try:
        return OUTCOME_BY_REASON[reason_code]
    except (KeyError, TypeError):
        raise ValueError("未知的原因碼：請先在 OUTCOME_BY_REASON 登記") from None
