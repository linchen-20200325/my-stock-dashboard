"""src/data/portfolio/sheet_readonly_client.py — 個人持股「唯讀」Google Sheet 客戶端（L1）。

§8.2 layer:L1 Data。**不 import streamlit**；HTTP 經可注入的 `Transport`（測試用假 transport，
產品預設 `RequestsTransport`）。只依賴 L0 政策常數、`infra.oauth` 的純工具、同層 `oauth_nonce_store` 與
`gsheet_portfolio` 的純解析器／表頭常數。

做什麼（只這四件事）
====================
1. `build_authorize_url`：組授權網址（scope 恰三個且只讀、`access_type=online`、`include_granted_scopes=false`、
   不用 `prompt=none`、⛔ 不帶 `login_hint`——登入鈕任何訪客都看得到，擁有者 email 不得進網址）。
2. `complete_authorization`：驗 state（nonce 一次性、綁瀏覽器）→ 以授權碼換 token → 驗證
   `scope` 集合恰等於三個、id_token 的 `aud`＝client_id、`iss`＝Google、`email_verified`、`email`＝擁有者、未過期。
   任一不符 → 丟 token、盡力 revoke、丟 `SheetReadonlyError`。
3. `read_portfolio_sheet`：**只**對鎖定的 Sheet 發一個 GET（`portfolios!A:E`），驗表頭＝`gsheet_portfolio._HEADERS`，
   解析（`parse_portfolio_records(keep_blank=True)`）。讀前檢查到期（預留 60 秒）；401／403／404／429／5xx 各有原因碼，
   ⛔ 不重試。
4. `revoke_token`：盡力撤銷（⛔ 不丟例外；回是否成功）。

不做什麼（刻意）
================
⛔ 不寫入 Sheet（只有 GET values；POST 只限 token／revoke）；⛔ 不用 gspread；⛔ 不落盤、不用 cache、不寫環境變數；
⛔ 不碰舊 OAuth 流程（`oauth_state`）、不碰 Service Account；⛔ log 只記原因碼（絕不含 token／code／secret／email／Sheet ID／回應本文）；
⛔ 不保存 refresh token（`access_type=online`；若回應竟帶 refresh_token → 拒絕並撤銷）。

⚠️ 已知限制（據實標明）
-----------------------
- id_token **不驗簽章**：它由本 server 以 client_secret 經 TLS 直接向 Google token 端點換得
  （OpenID Connect Core §3.1.3.7：此情況可以 TLS 驗證取代簽章驗證；同 `infra.oauth.decode_id_token_email` 的既有作法）。
- 刻意不重用 `infra.oauth.exchange_code_for_tokens`：它直接綁 `requests.post`（無法注入 transport、無法在測試中證明「零網路」），
  且不驗 scope／aud／iss；本檔改走注入式 transport，並重用 `generate_state`／`sanitize_error_code`／`OAuthError`。
"""
from __future__ import annotations

import base64
import json
import logging
import math
import re
import time
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Protocol

from infra.oauth import OAuthError, generate_state, sanitize_error_code
from shared import sheet_readonly_oauth_policy as P
from src.data.portfolio import oauth_nonce_store
from src.data.portfolio.gsheet_portfolio import (
    READ_SCHEMA_MISMATCH, _HEADERS, PortfolioReadTally, parse_portfolio_records, tally_portfolio_records,
)

_log = logging.getLogger("sheet_readonly_client")

_SHEET_ID_RX = re.compile(P.SHEET_ID_PATTERN)
_THOUSANDS_RX = re.compile(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?")
#: 讀取網址的路徑只准長這樣：`/v4/spreadsheets/<ID>/values/portfolios!A:E`（range 已百分比編碼）。
_SHEET_PATH_RX = re.compile(
    r"/v4/spreadsheets/" + P.SHEET_ID_PATTERN + "/values/" + re.escape(urllib.parse.quote(P.SHEET_RANGE_A1, safe="")))


class SheetReadonlyError(OAuthError):
    """所有失敗一律丟這個；`str(e)`／`e.reason` ＝ 原因碼（⛔ 不含任何值）。

    繼承 `infra.oauth.OAuthError`：既有「只接 OAuthError」的呼叫端不必另外處理。
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _fail(reason: str) -> SheetReadonlyError:
    """記一筆「只含原因碼」的 log，回要丟的例外。"""
    _log.warning("holdings_readonly reason=%s", reason)
    return SheetReadonlyError(reason)


# ════════════════════════════════════════════════════════════════════
# Transport
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class HttpResponse:
    status: int
    text: str = field(default="", repr=False)   # 回應本文可能含 token：⛔ 不進 repr


class Transport(Protocol):
    """注入式 HTTP。實作不得跟隨轉址（主機白名單只管第一跳）。"""

    def send(self, method: str, url: str, *, headers: "Mapping[str, str] | None" = None,
             form: "Mapping[str, str] | None" = None, timeout: float = P.HTTP_TIMEOUT_SEC) -> HttpResponse: ...


class RequestsTransport:
    """產品預設 transport（`requests`；延遲 import；不跟隨轉址）。測試一律改注入假 transport。"""

    def send(self, method: str, url: str, *, headers: "Mapping[str, str] | None" = None,
             form: "Mapping[str, str] | None" = None, timeout: float = P.HTTP_TIMEOUT_SEC) -> HttpResponse:
        import requests
        resp = requests.request(method, url, headers=dict(headers or {}), data=dict(form) if form else None,
                                timeout=timeout, allow_redirects=False)
        return HttpResponse(status=int(resp.status_code), text=resp.text)


# ════════════════════════════════════════════════════════════════════
# 設定
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class HoldingsReadonlyConfig:
    """secrets `[ui2_holdings_readonly]` 解析結果。秘密欄位不進 repr。"""

    client_id: str = field(repr=False)
    client_secret: str = field(repr=False)
    redirect_uri: str = field(repr=False)
    owner_email: str = field(repr=False)
    sheet_id: str = field(repr=False)


def _enabled(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return isinstance(value, str) and value.strip().lower() in P.SECRET_ENABLED_ON_STRINGS


def _redirect_ok(uri: str) -> bool:
    parsed = urllib.parse.urlsplit(uri)
    if parsed.scheme == "https" and parsed.hostname:
        return not parsed.fragment
    return parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1") and not parsed.fragment


def parse_config(section: "Mapping[str, Any] | None") -> "tuple[HoldingsReadonlyConfig | None, str | None]":
    """secrets 區段 → `(設定, 原因碼)`。設定可用時原因碼為 None；否則設定為 None：

    區段缺 → `not_configured`；`enabled` 非開 → `disabled`；欄位缺／空／格式不合 → `config_invalid`。
    ⛔ 不猜、不補預設值；呼叫端（L3）把任何 None 都當「未設定」，且**此時不得有任何網路呼叫**。
    """
    if not isinstance(section, Mapping) or not section:
        return None, P.REASON_NOT_CONFIGURED
    if not _enabled(section.get(P.SECRET_KEY_ENABLED)):
        return None, P.REASON_DISABLED
    values: dict[str, str] = {}
    for key in P.SECRET_REQUIRED_KEYS:
        raw = section.get(key)
        if not isinstance(raw, str) or not raw.strip():
            return None, P.REASON_CONFIG_INVALID
        values[key] = raw.strip()
    if not _SHEET_ID_RX.fullmatch(values[P.SECRET_KEY_SHEET_ID]):
        return None, P.REASON_CONFIG_INVALID
    if not _redirect_ok(values[P.SECRET_KEY_REDIRECT_URI]):
        return None, P.REASON_CONFIG_INVALID
    owner = values[P.SECRET_KEY_OWNER_EMAIL]
    if owner.count("@") != 1 or owner.startswith("@") or owner.endswith("@"):
        return None, P.REASON_CONFIG_INVALID
    return HoldingsReadonlyConfig(
        client_id=values[P.SECRET_KEY_CLIENT_ID], client_secret=values[P.SECRET_KEY_CLIENT_SECRET],
        redirect_uri=values[P.SECRET_KEY_REDIRECT_URI], owner_email=owner,
        sheet_id=values[P.SECRET_KEY_SHEET_ID]), None


# ════════════════════════════════════════════════════════════════════
# 內部：送出請求（主機白名單＋方法／端點配對）
# ════════════════════════════════════════════════════════════════════
def _send(transport: Transport, method: str, url: str, *, headers: "Mapping[str, str] | None" = None,
          form: "Mapping[str, str] | None" = None) -> HttpResponse:
    """唯一的出口。僅允許：POST token／revoke、GET 鎖定 Sheet 的 values。其餘（含主機不在白名單）一律拒絕、不送。"""
    try:
        parsed = urllib.parse.urlsplit(url)
        bad_authority = bool(parsed.username or parsed.password or parsed.port)
    except ValueError:
        raise _fail(P.REASON_HOST_NOT_ALLOWED) from None
    if parsed.scheme != "https" or parsed.hostname not in P.ALLOWED_HOSTS or bad_authority:
        raise _fail(P.REASON_HOST_NOT_ALLOWED)
    post_ok = method == "POST" and url in (P.URL_TOKEN, P.URL_REVOKE)
    get_ok = (method == "GET" and parsed.hostname == P.HOST_SHEETS and not parsed.query and not parsed.fragment
              and bool(_SHEET_PATH_RX.fullmatch(parsed.path)))
    if not (post_ok or get_ok):
        raise _fail(P.REASON_HOST_NOT_ALLOWED)
    try:
        resp = transport.send(method, url, headers=headers, form=form, timeout=P.HTTP_TIMEOUT_SEC)
    except Exception as exc:  # noqa: BLE001 — 只取例外類別名當 log；⛔ 不外傳訊息（可能含網址／token）
        _log.warning("holdings_readonly reason=%s exc=%s", P.REASON_NETWORK, type(exc).__name__)
        raise SheetReadonlyError(P.REASON_NETWORK) from None
    if not isinstance(resp, HttpResponse) or not isinstance(resp.status, int):
        raise _fail(P.REASON_RESPONSE_INVALID)
    return resp


def _json_object(resp: HttpResponse, reason: str) -> dict:
    try:
        data = json.loads(resp.text)
    except (ValueError, TypeError):
        raise _fail(reason) from None
    if not isinstance(data, dict):
        raise _fail(reason)
    return data


# ════════════════════════════════════════════════════════════════════
# 1. 授權網址 ／ state
# ════════════════════════════════════════════════════════════════════
def issue_login_state(binding_hash: "str | None", existing: "str | None" = None) -> str:
    """產生（或延長既有）一次性 state，綁定瀏覽器。讀不到瀏覽器綁定值 → `no_browser_binding`（fail closed）。"""
    state = existing if isinstance(existing, str) and existing.startswith(P.STATE_PREFIX) else (
        P.STATE_PREFIX + generate_state())
    if not oauth_nonce_store.issue(state, binding_hash):
        raise _fail(P.REASON_NO_BROWSER_BINDING)
    return state


def build_authorize_url(cfg: HoldingsReadonlyConfig, state: str) -> str:
    """組授權網址。固定參數見模組說明；⛔ 不含擁有者 email、Sheet ID、client_secret。"""
    if not isinstance(state, str) or not state.startswith(P.STATE_PREFIX):
        raise _fail(P.REASON_CSRF_REJECTED)
    params = (
        ("client_id", cfg.client_id),
        ("redirect_uri", cfg.redirect_uri),
        ("response_type", P.OAUTH_RESPONSE_TYPE),
        ("scope", " ".join(P.REQUESTED_SCOPES)),
        ("access_type", P.OAUTH_ACCESS_TYPE),
        ("include_granted_scopes", P.OAUTH_INCLUDE_GRANTED_SCOPES),
        ("state", state),
    )
    return f"{P.URL_AUTHORIZE}?{urllib.parse.urlencode(params)}"


def interpret_callback(query: "Mapping[str, Any]") -> "tuple[str | None, str | None, str | None]":
    """回呼參數 → `(code, state, error)`。**只讀這三個鍵**；值必須是單一字串（多值／非字串 → 視為缺）。

    `error` 先過 `sanitize_error_code`（網址來的不可信輸入）。三者皆缺 → 全 None（呼叫端視為「不是回呼」）。
    """
    def pick(key: str) -> "str | None":
        v = query.get(key) if isinstance(query, Mapping) else None
        return v if isinstance(v, str) and v else None
    err = pick("error")
    return pick("code"), pick("state"), (sanitize_error_code(err) if err else None)


# ════════════════════════════════════════════════════════════════════
# 2. 換 token ＋ 驗證
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class HoldingsReadonlyTokens:
    """已驗證通過的短效 access token。只放記憶體（`st.session_state` 私有 key，由 L3 負責）；repr 不含 token。"""

    access_token: str = field(repr=False)
    expires_at: float

    def __repr__(self) -> str:  # 雙保險：任何格式化都不可能帶出 token
        return f"HoldingsReadonlyTokens(expires_at={self.expires_at!r})"


def _normalize_scopes(raw: Any) -> "frozenset[str] | None":
    if not isinstance(raw, str) or not raw.strip():
        return None
    return frozenset(P.SCOPE_ALIASES.get(s, s) for s in raw.split())


def _decode_id_token_payload(id_token: Any) -> "dict | None":
    """JWT payload 無驗簽解碼（理由見模組說明）；任何失敗 → None，絕不 raise。"""
    if not isinstance(id_token, str):
        return None
    try:
        segment = id_token.split(".")[1]
        segment += "=" * (-len(segment) % 4)
        data = json.loads(base64.urlsafe_b64decode(segment))
    except Exception:  # noqa: BLE001 — 防禦性：回 None 由呼叫端轉成原因碼
        return None
    return data if isinstance(data, dict) else None


def _email_verified(v: Any) -> bool:
    return v is True or (isinstance(v, str) and v.strip().lower() == "true")


def _iss_ok(iss: Any) -> bool:
    """`iss` 必須是字串且在 Google 發行者白名單內。⚠️ 非字串（list／dict 不可雜湊）直接做 `in frozenset` 會丟 `TypeError`，
    變成未捕捉例外、剛換到的 token 也不會被撤銷——所以先 `isinstance` 再比對（任何型別異常 → False → 走 `_reject_and_revoke`）。"""
    return isinstance(iss, str) and iss in P.ID_TOKEN_ISSUERS


def _aud_ok(aud: Any, azp: Any, client_id: str) -> bool:
    if isinstance(aud, str):
        return aud == client_id
    if isinstance(aud, list) and client_id in aud:
        return len(aud) == 1 or azp == client_id
    return False


def _number(v: Any) -> "float | None":
    """JSON 數值 → 有限 float；布林／非數值／非有限／**大到轉不成 float 的整數**（Python 的 `int` 沒有上限；
    `float(10**400)` 與 `math.isfinite(10**400)` 都丟 `OverflowError`）→ None。呼叫端把 None 轉成既有原因碼。"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    try:
        out = float(v)
    except ArithmeticError:        # OverflowError 是其子類
        return None
    return out if math.isfinite(out) else None


def revoke_token(token: str, transport: Transport) -> bool:
    """盡力撤銷。**不丟例外**；回是否確認撤銷成功（200）。log 只記原因碼。"""
    if not isinstance(token, str) or not token:
        return False
    try:
        resp = _send(transport, "POST", P.URL_REVOKE, form={"token": token},
                     headers={"Content-Type": "application/x-www-form-urlencoded"})
    except SheetReadonlyError:
        return False
    if resp.status != 200:
        _log.warning("holdings_readonly reason=%s op=revoke", P.REASON_HTTP_OTHER)
        return False
    return True


def _reject_and_revoke(transport: Transport, tokens: Mapping[str, Any], reason: str) -> SheetReadonlyError:
    """丟棄 token：盡力撤銷回應裡的 access／refresh token，回要丟的例外（原因碼）。"""
    for key in ("access_token", "refresh_token"):
        value = tokens.get(key)
        if isinstance(value, str) and value:
            revoke_token(value, transport)
    return _fail(reason)


def verify_callback(*, code: "str | None", state: "str | None", binding_hash: "str | None") -> None:
    """回呼的**第一道關**（不碰網路）：參數形狀 → state 是本流程發的 → nonce 一次性消耗＋綁瀏覽器。

    任一不符丟 `SheetReadonlyError`。L3 必須在這一步通過**之後**才可動既有 session（丟舊 token 等）——
    偽造的 `?code=x&state=ro1.forged` 連結不得登出已授權的使用者。nonce 一經消耗即作廢（成敗皆然）。
    """
    if not isinstance(code, str) or not code or len(code) > 4096 or not isinstance(state, str):
        raise _fail(P.REASON_CALLBACK_BAD_PARAMS)
    consume_callback_state(state=state, binding_hash=binding_hash)


def consume_callback_state(*, state: "str | None", binding_hash: "str | None") -> None:
    """只驗 state（供 `?error=` 回呼用：Google 的拒絕回呼也帶 state）。失敗丟 `csrf_rejected`；成功即消耗 nonce。"""
    if not isinstance(state, str) or not state.startswith(P.STATE_PREFIX):
        raise _fail(P.REASON_CSRF_REJECTED)               # 不是本流程的 state：不動 nonce 表
    ok, nonce_reason = oauth_nonce_store.consume(state, binding_hash)
    if not ok:
        _log.warning("holdings_readonly reason=%s nonce=%s", P.REASON_CSRF_REJECTED, nonce_reason)
        raise SheetReadonlyError(P.REASON_CSRF_REJECTED)


def report_unexpected_failure(exc: BaseException) -> None:
    """L3 的 fail-closed 兜底用：記一筆「只含原因碼＋例外類別名」的 log（⛔ 不含訊息／traceback／任何值）。"""
    _log.warning("holdings_readonly reason=%s exc=%s", P.REASON_UNEXPECTED_ERROR, type(exc).__name__)


def report_failsafe_step_failure(step: str, exc: BaseException) -> None:
    """L3 兜底路徑裡「某一步自己又失敗」時記一筆 log：只含**固定步驟碼**＋例外類別名（⛔ 不含訊息／traceback／任何值）。

    `step` 必須是 `P.FAILSAFE_STEPS` 之一；不認得的一律改記 `P.FAILSAFE_STEP_UNKNOWN`（⛔ 呼叫端字串不進 log）。
    **本函式不丟例外**（L3 兜底路徑不得再丟）。終點說明：若 logging 子系統本身壞了（例如自訂 Filter 丟例外），
    已經沒有任何地方可以再回報 —— 此時只能不再遞迴、直接返回；這個「最後一步」不洩密由測試守住
    （`tests/test_p3_holdings_failsafe_logging.py`）。與標準庫 `logging.Handler.handleError` 的取捨同向。
    """
    # 守衛 B 的白名單變數名。⛔ 用 `type(step) is str`（不是 isinstance）：str 子類可覆寫 __hash__／__eq__／__str__，
    # 會讓這一行在 try 之外丟例外（本函式必須絕不外丟），或讓子類的 __str__ 把任意字串帶進 log。
    reason = step if type(step) is str and step in P.FAILSAFE_STEPS else P.FAILSAFE_STEP_UNKNOWN
    try:
        _log.warning("holdings_readonly reason=%s step=%s exc=%s", P.REASON_UNEXPECTED_ERROR, reason, type(exc).__name__)
    except Exception:  # noqa: BLE001 — 終點：logging 自己壞了，無處可再報；不遞迴、不洩密、不丟
        return


def complete_authorization(cfg: HoldingsReadonlyConfig, *, code: "str | None", state: "str | None",
                           binding_hash: "str | None", transport: Transport,
                           now: Callable[[], float] = time.time) -> HoldingsReadonlyTokens:
    """回呼處理（一次做完）：`verify_callback` → `exchange_and_verify`。成功回 `HoldingsReadonlyTokens`；任何失敗丟 `SheetReadonlyError`。"""
    verify_callback(code=code, state=state, binding_hash=binding_hash)
    return exchange_and_verify(cfg, code=code, transport=transport, now=now)


def exchange_and_verify(cfg: HoldingsReadonlyConfig, *, code: str, transport: Transport,
                        now: Callable[[], float] = time.time) -> HoldingsReadonlyTokens:
    """回呼的第二段（呼叫端已通過 `verify_callback`）：授權碼換 token → 驗 scope／id_token／擁有者。"""
    resp = _send(transport, "POST", P.URL_TOKEN, headers={"Content-Type": "application/x-www-form-urlencoded"},
                 form={"code": code, "client_id": cfg.client_id, "client_secret": cfg.client_secret,
                       "redirect_uri": cfg.redirect_uri, "grant_type": "authorization_code"})
    if resp.status != 200:
        try:
            _code = sanitize_error_code(json.loads(resp.text).get("error"))
        except Exception:  # noqa: BLE001
            _code = sanitize_error_code(None)
        _log.warning("holdings_readonly reason=%s http=%s google_error=%s",
                     P.REASON_TOKEN_EXCHANGE_FAILED, resp.status, _code)
        raise SheetReadonlyError(P.REASON_TOKEN_EXCHANGE_FAILED)
    tokens = _json_object(resp, P.REASON_TOKEN_RESPONSE_INVALID)

    access = tokens.get("access_token")
    if not isinstance(access, str) or not access:
        raise _reject_and_revoke(transport, tokens, P.REASON_TOKEN_RESPONSE_INVALID)
    if str(tokens.get("token_type", "")).lower() != "bearer":
        raise _reject_and_revoke(transport, tokens, P.REASON_TOKEN_RESPONSE_INVALID)
    if "refresh_token" in tokens:                          # online-only：不該有；有就整組拒絕＋撤銷
        raise _reject_and_revoke(transport, tokens, P.REASON_UNEXPECTED_GRANT)
    if _normalize_scopes(tokens.get("scope")) != P.EXPECTED_SCOPE_SET:
        raise _reject_and_revoke(transport, tokens, P.REASON_SCOPE_MISMATCH)
    expires_in = _number(tokens.get("expires_in"))
    if expires_in is None or expires_in <= 0:
        raise _reject_and_revoke(transport, tokens, P.REASON_TOKEN_RESPONSE_INVALID)

    claims = _decode_id_token_payload(tokens.get("id_token"))
    t_now = float(now())
    exp = _number(claims.get("exp")) if claims else None
    if (claims is None or exp is None or exp <= t_now
            or not _iss_ok(claims.get("iss"))
            or not _aud_ok(claims.get("aud"), claims.get("azp"), cfg.client_id)
            or not _email_verified(claims.get("email_verified"))):
        raise _reject_and_revoke(transport, tokens, P.REASON_ID_TOKEN_INVALID)
    email = claims.get("email")
    if not isinstance(email, str) or email.strip().lower() != cfg.owner_email.strip().lower():
        raise _reject_and_revoke(transport, tokens, P.REASON_NOT_OWNER)
    return HoldingsReadonlyTokens(access_token=access, expires_at=t_now + expires_in)


# ════════════════════════════════════════════════════════════════════
# 3. 讀取鎖定的 Sheet（只 GET）
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class SheetReadResult:
    """讀取結果（L1 純資料）。`header_state`：`ok`／`empty`（整張表沒有任何非空白格）。

    `records`＝**可顯示**的列（有限正數或缺值 None；⛔ NaN／±inf 不在內）。`tally`＝**資料層等價計數**（`PortfolioReadTally`；
    由 `gsheet_portfolio.tally_portfolio_records(…, keep_blank=True)` 對**未去重、未排序、未預先過濾**的全部非空白列產生）。
    兩者的差只有一項：NaN／+inf 的列在 `tally.rows`（資料層現況：只揭露、不過濾）而不在 `records`（⛔ 不顯示非有限值）。
    ⚠️ **整張空表**（`header_state == "empty"`）與**只有表頭、0 資料列**（`header_state == "ok"` 且 `tally.raw == 0`）是兩件事，
    `tally` 兩者都是「ok、全 0」（與資料層 `load_portfolio_tallied` 現況一致）——要分開記錄請看 `header_state`。
    """

    records: "tuple[dict[str, Any], ...]"     # `{ticker, lots, avg_price}`，缺值為 None（⛔ 不是 0）
    rows_seen: int                             # 資料區非空白列數（＝ `tally.raw`）
    rows_dropped: int                          # 其中不可顯示的列數（ticker 空／數字不合法／≤0／非有限值）
    header_state: str
    portfolio_names: "tuple[str, ...]"         # 已保留列涉及的組合名稱（去重、保序；本階段僅供呈現層判斷是否多組合）
    tally: PortfolioReadTally = field(repr=False)
    unnamed_rows: int = 0                      # 非空白列中「name 欄空白」的列數（只揭露；⛔ 本階段不依組合名篩選）


def _blank(cell: Any) -> bool:
    return cell is None or (isinstance(cell, str) and not cell.strip())


def _tally_cell(cell: Any) -> Any:
    """張數／均價格子 → 交給資料層計數器的值。只做兩種正規化，其餘原樣交出（⛔ 不預先過濾、⛔ 不轉成 0）：

    · 千分位字串（`1,050.5`）→ 去逗號。資料層的 gspread `numericise_all` 也會把它轉成數字（且連 `1,05` 這種不規則逗號都去掉）；
      本層**只**認規則的千分位（`1,050`、`1,234,567.8`），不規則的（`1,05`）視為非數值——不猜（⛔ 與資料層刻意不同：更嚴）。
    · 含底線的字串（`1_0`）**不特別處理**：gspread 不轉它，但資料層後段的 `float("1_0")` 仍會得 10.0——兩邊最終相同（等價測試涵蓋）。
    · JSON 布林 → 非數值（`float(True)` 會變成 1.0，⛔ 不把 TRUE 當成 1 張；資料層取得的是字串，不會出現布林）。
    空白格維持空白（資料層 `keep_blank=True` 視為缺值 None）；NaN／±inf 原樣交出，由資料層計入 `kept_non_finite`／`non_finite`。
    """
    if isinstance(cell, bool):
        return "bool"
    if isinstance(cell, str):
        if _THOUSANDS_RX.fullmatch(cell.strip()):
            return cell.strip().replace(",", "")
    return cell


def _row_record(raw: Any) -> "dict[str, Any] | None":
    """資料列 → 交給資料層計數器的 record；整列空白 → None（不算「列」，只算 `blank_rows`）。欄位順序：name, ticker, lots, avg_price。"""
    row = list(raw[:P.SHEET_COLUMN_COUNT]) + [""] * (P.SHEET_COLUMN_COUNT - len(raw))
    if all(_blank(c) for c in row):
        return None
    return {"name": ("" if row[0] is None else str(row[0])).strip(),
            "ticker": "" if row[1] is None else str(row[1]),
            "lots": _tally_cell(row[2]), "avg_price": _tally_cell(row[3])}


def _displayable(row: "dict[str, Any]") -> bool:
    """可顯示＝缺值（None）或有限數。NaN／±inf 的列不顯示（資料層只揭露不過濾；顯示層不得出現非有限值）。"""
    return all(row[k] is None or math.isfinite(row[k]) for k in ("lots", "avg_price"))


def _tally_of(recs: "list[dict[str, Any]]", *, keep_blank_rows: int, body_rows: int) -> PortfolioReadTally:
    """全部非空白列 → 資料層等價計數（`keep_blank=True`）。

    恆等式由資料層 `_verify_tally_identities` 在執行期強制；違反（＝本層有 bug）→ 以 `response_invalid` fail closed，⛔ 不外傳訊息。
    ⚠️ 組合名分區（`blank_name_rows`／`other_name_rows`）刻意為 0：本階段**沒有「選定組合名」概念**（不憑空新增），
    所以計數涵蓋整張 `portfolios` 分頁的全部非空白列；多組合時 `raw` 是各組合加總（見 `SheetReadResult.portfolio_names`）。
    """
    try:
        return tally_portfolio_records(recs, keep_blank=True, sheet_data_rows=body_rows, blank_rows=keep_blank_rows)
    except ValueError:
        raise _fail(P.REASON_RESPONSE_INVALID) from None


def _build_url(sheet_id: str) -> str:
    if not _SHEET_ID_RX.fullmatch(sheet_id or ""):
        raise _fail(P.REASON_CONFIG_INVALID)
    quoted_range = urllib.parse.quote(P.SHEET_RANGE_A1, safe="")
    return f"{P.URL_SHEETS_VALUES_PREFIX}{urllib.parse.quote(sheet_id, safe='')}/values/{quoted_range}"


_STATUS_REASON = {401: P.REASON_HTTP_401, 403: P.REASON_HTTP_403, 404: P.REASON_HTTP_404, 429: P.REASON_HTTP_429}


def read_portfolio_sheet(tokens: HoldingsReadonlyTokens, cfg: HoldingsReadonlyConfig, transport: Transport,
                         now: Callable[[], float] = time.time) -> SheetReadResult:
    """對鎖定的 Sheet 發**一個** GET（`portfolios!A:E`）並解析。⛔ 不重試、⛔ 不寫入。

    讀前檢查到期（預留 `TOKEN_EXPIRY_LEEWAY_SEC` 秒）：已到期 → `token_expired`，**不發請求**。
    """
    if float(now()) + P.TOKEN_EXPIRY_LEEWAY_SEC >= tokens.expires_at:
        raise _fail(P.REASON_TOKEN_EXPIRED)
    url = _build_url(cfg.sheet_id)
    resp = _send(transport, "GET", url, headers={"Authorization": f"Bearer {tokens.access_token}"})
    if resp.status != 200:
        if resp.status in _STATUS_REASON:
            raise _fail(_STATUS_REASON[resp.status])
        raise _fail(P.REASON_HTTP_5XX if 500 <= resp.status < 600 else P.REASON_HTTP_OTHER)
    body = _json_object(resp, P.REASON_RESPONSE_INVALID)
    values = body.get("values", [])
    if not isinstance(values, list) or not all(isinstance(r, list) for r in values):
        raise _fail(P.REASON_RESPONSE_INVALID)
    if len(values) > P.SHEET_MAX_ROWS:
        raise _fail(P.REASON_TOO_MANY_ROWS)
    if not any(not _blank(c) for r in values for c in r):
        # 整張表空白：沒有表頭、沒有列。tally 與資料層一致（ok、全 0）；是否「整張空」由 header_state 區分。
        return SheetReadResult((), 0, 0, "empty", (), _tally_of([], keep_blank_rows=0, body_rows=0))
    header = [("" if c is None else str(c)).strip() for c in values[0][:len(_HEADERS)]]
    if header != list(_HEADERS) or any(not _blank(c) for c in values[0][len(_HEADERS):]):
        raise _fail(P.REASON_HEADER_MISMATCH)

    body = values[1:]
    try:
        recs = [rec for rec in (_row_record(raw) for raw in body) if rec is not None]   # 全部非空白列；不去重、不排序、不過濾
        tally = _tally_of(recs, keep_blank_rows=len(body) - len(recs), body_rows=len(body))
        kept = [(rec, parse_portfolio_records([rec], keep_blank=True)) for rec in recs]
        shown = [(rec, parsed[0]) for rec, parsed in kept if parsed and _displayable(parsed[0])]
    except ArithmeticError:
        # 回應是「合法 JSON」但某格是大到轉不成 float 的整數（例如 400 位）：資料層解析器 `float(value)` 丟 `OverflowError`
        # （`ArithmeticError` 子類）。這是一份不可信的回應 → 讀取失敗（`response_invalid`），⛔ 不外傳例外、不補值、不跳過該列。
        raise _fail(P.REASON_RESPONSE_INVALID) from None
    names = tuple(dict.fromkeys(rec["name"] for rec, _row in shown if rec["name"]))
    return SheetReadResult(tuple(row for _rec, row in shown), tally.raw, tally.raw - len(shown), "ok", names, tally,
                           unnamed_rows=sum(1 for rec in recs if not rec["name"]))


def schema_mismatch_tally() -> PortfolioReadTally:
    """表頭不符的「非 ok」計數（所有計數 UNKNOWN＝None，⛔ 不是 0）。與資料層 `load_portfolio_tallied` 的表頭不符狀態一致。"""
    return PortfolioReadTally(status=READ_SCHEMA_MISMATCH, keep_blank=True)
