"""個人持股唯讀接入 —— 原因碼 SSOT（L0；零 I/O、零 streamlit、零依賴）。

為什麼獨立成檔（不放在 `shared/sheet_readonly_oauth_policy.py`）
==============================================================
既有守衛 `tests/test_ui2_batch3.py::check_no_oauth_or_sheet` 禁止 `shared/ui2_contract/` 內任何檔 import
路徑含 `oauth` 的模組（👤 我的頁不得碰 OAuth）。授權軸契約 `holdings_auth.py` 需要原因碼，
故原因碼 SSOT 放在這個**不含 oauth 字樣**的 L0 檔；`shared/sheet_readonly_oauth_policy.py` 具名 re-export，
L1／L3 一律經 policy 取用（`P.REASON_*`），同一份常數只有一個定義處。

原因碼只描述「哪一類失敗」，⛔ 不放任何值（token／email／Sheet ID／回應本文）。
"""
from __future__ import annotations

REASON_NOT_CONFIGURED = "not_configured"
REASON_DISABLED = "disabled"
REASON_CONFIG_INVALID = "config_invalid"
REASON_NO_BROWSER_BINDING = "no_browser_binding"
REASON_CSRF_REJECTED = "csrf_rejected"
REASON_CALLBACK_ERROR = "callback_error"          # Google 帶回 ?error=
REASON_CALLBACK_BAD_PARAMS = "callback_bad_params"
REASON_TOKEN_EXCHANGE_FAILED = "token_exchange_failed"
REASON_TOKEN_RESPONSE_INVALID = "token_response_invalid"
REASON_SCOPE_MISMATCH = "scope_mismatch"
REASON_UNEXPECTED_GRANT = "unexpected_grant"      # 回應帶了 refresh_token（本設計 online-only）
REASON_ID_TOKEN_INVALID = "id_token_invalid"      # 缺／格式錯／aud／iss／email_verified／exp
REASON_NOT_OWNER = "not_owner"
REASON_TOKEN_EXPIRED = "token_expired"            # 本地到期（含預留秒數），未發請求
REASON_HTTP_401 = "http_401"
REASON_HTTP_403 = "http_403"
REASON_HTTP_404 = "http_404"
REASON_HTTP_429 = "http_429"
REASON_HTTP_5XX = "http_5xx"
REASON_HTTP_OTHER = "http_other"
REASON_NETWORK = "network"
REASON_HOST_NOT_ALLOWED = "host_not_allowed"
REASON_RESPONSE_INVALID = "response_invalid"
REASON_HEADER_MISMATCH = "header_mismatch"
REASON_TOO_MANY_ROWS = "too_many_rows"
REASON_LOGGED_OUT = "logged_out"
REASON_UNEXPECTED_ERROR = "unexpected_error"      # L3 兜底：沒預期到的例外（fail closed；只記這個碼，⛔ 不記例外訊息）

# ── L3 兜底路徑「某一步自己失敗」的 log 步驟碼（⛔ 不是畫面原因碼：不進 ALL_REASONS／不對映結局／不顯示給使用者）──
# 只用在 log：與 `REASON_UNEXPECTED_ERROR` 並列，標明兜底路徑裡「哪一步」又失敗。刻意不叫 REASON_*（避免被當成使用者可見原因碼）。
FAILSAFE_STEP_REPORT = "failsafe_report_failed"      # 兜底第一步：寫 `unexpected_error` 那筆 log 本身失敗
FAILSAFE_STEP_REVOKE = "failsafe_revoke_failed"      # 兜底第二步：盡力撤銷 token 失敗（不阻擋丟棄）
FAILSAFE_STEP_SESSION = "failsafe_session_failed"    # 兜底第三步：丟私有狀態／寫失敗標記時 session 碰不了
FAILSAFE_STEP_UNKNOWN = "failsafe_unknown_step"      # 呼叫端傳了不認得的步驟碼（防呆；⛔ 不把呼叫端字串寫進 log）
FAILSAFE_STEPS = frozenset({
    FAILSAFE_STEP_REPORT, FAILSAFE_STEP_REVOKE, FAILSAFE_STEP_SESSION, FAILSAFE_STEP_UNKNOWN,
})

ALL_REASONS = frozenset({
    REASON_NOT_CONFIGURED, REASON_DISABLED, REASON_CONFIG_INVALID, REASON_NO_BROWSER_BINDING,
    REASON_CSRF_REJECTED, REASON_CALLBACK_ERROR, REASON_CALLBACK_BAD_PARAMS,
    REASON_TOKEN_EXCHANGE_FAILED, REASON_TOKEN_RESPONSE_INVALID, REASON_SCOPE_MISMATCH,
    REASON_UNEXPECTED_GRANT, REASON_ID_TOKEN_INVALID, REASON_NOT_OWNER, REASON_TOKEN_EXPIRED,
    REASON_HTTP_401, REASON_HTTP_403, REASON_HTTP_404, REASON_HTTP_429, REASON_HTTP_5XX,
    REASON_HTTP_OTHER, REASON_NETWORK, REASON_HOST_NOT_ALLOWED, REASON_RESPONSE_INVALID,
    REASON_HEADER_MISMATCH, REASON_TOO_MANY_ROWS, REASON_LOGGED_OUT, REASON_UNEXPECTED_ERROR,
})

#: 這些原因＝「登入已失效，重新登入即可」（畫面走「失效」態，不是紅色錯誤）。
REASONS_EXPIRED = frozenset({REASON_TOKEN_EXPIRED, REASON_HTTP_401})
