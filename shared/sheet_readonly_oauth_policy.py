"""shared/sheet_readonly_oauth_policy.py — New UI2「個人持股唯讀接入」OAuth 政策常數 SSOT（L0）。

純常數＋兩支純函式（XSRF cookie 解遮罩）；只依賴 L0 `shared.oauth_csrf_policy`。零 I/O、零 streamlit。
使用端：L1 `src/data/portfolio/sheet_readonly_client.py`、L3 `src/services/ui2_holdings_readonly_service.py`、
L0 `shared/ui2_contract/holdings_auth.py`。

為什麼獨立於 `infra/oauth.py`（不沿用舊 OAuth）
================================================
舊 OAuth 寫死寫入 scope（`spreadsheets`／`drive.file`）、`access_type=offline`、`include_granted_scopes=true`
——對「只讀一本持股表」過寬。本政策改用**專用 OAuth client**（secrets 區段 `[ui2_holdings_readonly]`）：
scope 恰三個且只讀、`access_type=online`（不發 refresh token）、`include_granted_scopes=false`
（不累積其他授權）、不用 `prompt=none`。
"""
from __future__ import annotations

import binascii
import hashlib

from shared.oauth_csrf_policy import STREAMLIT_XSRF_COOKIE_NAME
from shared.ui2_contract.holdings_reasons import (  # noqa: F401  原因碼 SSOT 在 holdings_reasons（理由見該檔）；此處具名 re-export，L1／L3 一律 P.REASON_*
    ALL_REASONS,
    REASONS_EXPIRED,
    REASON_NOT_CONFIGURED,
    REASON_DISABLED,
    REASON_CONFIG_INVALID,
    REASON_NO_BROWSER_BINDING,
    REASON_CSRF_REJECTED,
    REASON_CALLBACK_ERROR,
    REASON_CALLBACK_BAD_PARAMS,
    REASON_TOKEN_EXCHANGE_FAILED,
    REASON_TOKEN_RESPONSE_INVALID,
    REASON_SCOPE_MISMATCH,
    REASON_UNEXPECTED_GRANT,
    REASON_ID_TOKEN_INVALID,
    REASON_NOT_OWNER,
    REASON_TOKEN_EXPIRED,
    REASON_HTTP_401,
    REASON_HTTP_403,
    REASON_HTTP_404,
    REASON_HTTP_429,
    REASON_HTTP_5XX,
    REASON_HTTP_OTHER,
    REASON_NETWORK,
    REASON_HOST_NOT_ALLOWED,
    REASON_RESPONSE_INVALID,
    REASON_HEADER_MISMATCH,
    REASON_TOO_MANY_ROWS,
    REASON_LOGGED_OUT,
    REASON_UNEXPECTED_ERROR,
    FAILSAFE_STEP_REPORT,
    FAILSAFE_STEP_REVOKE,
    FAILSAFE_STEP_SESSION,
    FAILSAFE_STEP_UNKNOWN,
    FAILSAFE_STEPS,
)

# ── secrets 區段（值只在 secrets；本檔只放鍵名）────────────────────────────
SECRETS_SECTION = "ui2_holdings_readonly"
SECRET_KEY_CLIENT_ID = "client_id"
SECRET_KEY_CLIENT_SECRET = "client_secret"
SECRET_KEY_REDIRECT_URI = "redirect_uri"
SECRET_KEY_OWNER_EMAIL = "owner_email"
SECRET_KEY_SHEET_ID = "sheet_id"
SECRET_KEY_ENABLED = "enabled"
#: 區段必須備齊的鍵（`enabled` 另判；缺任何一個 → 視為未設定）。
SECRET_REQUIRED_KEYS = (
    SECRET_KEY_CLIENT_ID, SECRET_KEY_CLIENT_SECRET, SECRET_KEY_REDIRECT_URI,
    SECRET_KEY_OWNER_EMAIL, SECRET_KEY_SHEET_ID,
)
#: `enabled` 只認這些字串為「開」（大小寫不拘）；bool True 亦為開；其餘（含沒設）一律關。
SECRET_ENABLED_ON_STRINGS = frozenset({"true", "1", "yes", "on"})

# ── scope（恰三個；寫入／Drive 一律不在其中）──────────────────────────────
SCOPE_SHEETS_READONLY = "https://www.googleapis.com/auth/spreadsheets.readonly"
SCOPE_OPENID = "openid"
SCOPE_EMAIL = "email"
#: Google 在 token 回應把 `email` 正規化成這個 URI；兩者視為同一個 scope（比對時折成 `email`）。
SCOPE_EMAIL_NORMALIZED_BY_GOOGLE = "https://www.googleapis.com/auth/userinfo.email"
#: 授權網址送出的 scope 順序（空白分隔）。
REQUESTED_SCOPES = (SCOPE_SHEETS_READONLY, SCOPE_OPENID, SCOPE_EMAIL)
#: 比對 token 回應用的「恰等於」集合（已折疊別名）。
EXPECTED_SCOPE_SET = frozenset(REQUESTED_SCOPES)
SCOPE_ALIASES = {SCOPE_EMAIL_NORMALIZED_BY_GOOGLE: SCOPE_EMAIL}

# ── 授權網址固定參數 ─────────────────────────────────────────────────────
OAUTH_ACCESS_TYPE = "online"             # 不發 refresh token
OAUTH_INCLUDE_GRANTED_SCOPES = "false"   # 不累積其他授權
OAUTH_RESPONSE_TYPE = "code"

# ── 主機白名單與固定端點（讀取網址在 L1 函式內組成；此處只放不含 Sheet ID 的部分）──────
HOST_ACCOUNTS = "accounts.google.com"
HOST_OAUTH2 = "oauth2.googleapis.com"
HOST_SHEETS = "sheets.googleapis.com"
ALLOWED_HOSTS = frozenset({HOST_ACCOUNTS, HOST_OAUTH2, HOST_SHEETS})
URL_AUTHORIZE = f"https://{HOST_ACCOUNTS}/o/oauth2/v2/auth"
URL_TOKEN = f"https://{HOST_OAUTH2}/token"
URL_REVOKE = f"https://{HOST_OAUTH2}/revoke"
URL_SHEETS_VALUES_PREFIX = f"https://{HOST_SHEETS}/v4/spreadsheets/"
#: id_token 的 `iss` 白名單（Google 兩種寫法）。
ID_TOKEN_ISSUERS = frozenset({"https://accounts.google.com", "accounts.google.com"})

# ── 讀取範圍：只讀 `portfolios!A:E`（表頭須等於既有 `_HEADERS`，由 L1 比對）──────────
SHEET_WORKSHEET = "portfolios"
SHEET_RANGE_A1 = "portfolios!A:E"
SHEET_COLUMN_COUNT = 5
#: 單次讀取列數上限；超過 ＝ 讀取失敗（⛔ 不靜默截斷）。
SHEET_MAX_ROWS = 10_000
#: Sheet ID 的合法字元與長度（防把 URL／路徑片段帶進讀取網址）。
SHEET_ID_PATTERN = r"[A-Za-z0-9_-]{10,128}"

# ── state（CSRF nonce）：加旗標前綴，與舊 OAuth 的 nonce 字串空間分開（共用 process 級 nonce 表）────
STATE_PREFIX = "ro1."

# ── 時間 ─────────────────────────────────────────────────────────────
#: token 到期前這麼多秒就視為已過期（不再送出請求）。
TOKEN_EXPIRY_LEEWAY_SEC = 60
HTTP_TIMEOUT_SEC = 15.0

# ── 私有 session key（⛔ 不用 `ui2_` 前綴：UI2 的 session key 一律 `ui2_` 起頭且會被畫面層讀寫；token 不得經過那條路）──
SESSION_KEY_TOKENS = "_holdings_ro_tokens"
SESSION_KEY_STATE = "_holdings_ro_state"
SESSION_KEY_AUTH_VIEW = "_holdings_ro_auth_view"

# ── XSRF cookie → 瀏覽器綁定雜湊（供 nonce 表綁定；與 `oauth_state._decode_xsrf_token` 同演算法的公開版）────────
#: v2 格式：`2|<mask hex>|<masked token hex>|<ts>`。
_XSRF_V2_PREFIX = "2"
_XSRF_V2_PARTS = 4
_XSRF_MASK_BYTES = 4

XSRF_COOKIE_NAME = STREAMLIT_XSRF_COOKIE_NAME


def decode_xsrf_cookie_token(raw) -> "bytes | None":
    """`_streamlit_xsrf` cookie 原文 → 解遮罩後的 token bytes；解析不了 → None。純函式。

    ⚠️ 不能比 cookie 字串（Streamlit 每個回應都換 mask）；不變的是 `masked XOR mask`。
    只認 v2；自寫解碼，⛔ 不 import streamlit 內部模組。與 `oauth_state._decode_xsrf_token` 的對照測試
    見 `tests/test_p3_holdings_policy.py`（兩者輸出必須逐位元相同）。
    """
    if not isinstance(raw, str):
        return None
    value = raw.strip().strip("\"'")
    parts = value.split("|")
    if len(parts) != _XSRF_V2_PARTS or parts[0] != _XSRF_V2_PREFIX:
        return None
    try:
        mask = binascii.a2b_hex(parts[1].encode("ascii"))
        masked = binascii.a2b_hex(parts[2].encode("ascii"))
        int(parts[3])
    except (binascii.Error, ValueError, UnicodeEncodeError):
        return None
    if len(mask) != _XSRF_MASK_BYTES or not masked:
        return None
    return bytes(b ^ mask[i % _XSRF_MASK_BYTES] for i, b in enumerate(masked))


def binding_hash_from_cookie(raw) -> "str | None":
    """cookie 原文 → `sha256(token bytes)` 的 hex（nonce 表只存這個雜湊）；讀不到／解析不了 → None。"""
    token = decode_xsrf_cookie_token(raw)
    return hashlib.sha256(token).hexdigest() if token else None
