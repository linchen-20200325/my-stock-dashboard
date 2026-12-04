"""src/services/ui2_holdings_readonly_service.py — New UI2「個人持股唯讀接入」L3 編排（唯一入口 `run_holdings_readonly()`）。

§8.2 layer:L3 Service（L6 `app_ui2.py` → 本檔 → L1 `sheet_readonly_client`；L0 政策／契約）。
⚠️ 刻意放在 `src/services/ui2/` **之外**：既有守衛 `tests/test_ui2_guards.py::check_ui2_dev_not_auth` 與 `check_vm_purity`
不准 UI2 範圍內處理登入回呼／碰 streamlit。⛔ 不得改名或搬進 `src/services/ui2/` 繞過那些守衛。

做什麼（每個 rerun 呼叫一次）
==============================
1. 讀 secrets 區段 `[ui2_holdings_readonly]`（`L1.parse_config`）。**旗標關（enabled 非開）／區段缺／欄位不合法 → UNCONFIGURED**：
   ⛔ 沒有任何網路呼叫、⛔ 不碰 query 參數／cookie／session 寫入、⛔ 不產生登入連結 —— 回傳的 panel 讓畫面與「沒有這個功能」逐位元相同。
2. 回呼：**只讀** query 的 `code`／`state`／`error`（`L1.interpret_callback`），處理後（成功或失敗，`finally`）清掉回呼參數；
   ⛔ 不自動 rerun（`st.rerun()`）。CSRF：state＝一次性 nonce，綁 `_streamlit_xsrf` cookie 解遮罩後的雜湊（沿 L0 公開版
   `binding_hash_from_cookie`；舊 `oauth_state` 的讀法只複製概念、不 import、不改）；讀不到 cookie → fail closed。
3. token／狀態只放 `st.session_state` 的**私有 key**（不用 `ui2_` 前綴；見 `shared.sheet_readonly_oauth_policy.SESSION_KEY_*`）。
   ⛔ 不用 cache／全域／環境變數／檔案／URL／cookie；⛔ log 只記原因碼（本檔自己不 log；L1 只記原因碼）。
4. 讀取：授權成功當下讀一次；之後只有使用者按「重新讀取」才讀（`on_reload`）。讀前檢查 `expires_at`（預留 60 秒，L1）：到期 →
   失效（丟 token、不發請求）。401→失效；403／404／429／5xx 等→錯誤（**保留 token**，使用者可手動重讀）。⛔ 不重試迴圈。
5. 登出＝丟 token＋盡力 revoke（失敗不阻擋）＋清掉私有 key。
6. 回傳 `HoldingsPanel`（凍結；無 token）。

AUTHORIZING（授權中）說明（據實）
-------------------------------
登入鈕是 `st.link_button`（新分頁導向 Google），伺服器端**看不到**那一下點擊；回呼處理在**同一個 run 內同步完成**。
所以 `HoldingsAuthState.AUTHORIZING` 是契約內存在、VM 會處理的過渡態，但本流程**不會**把它存進 session、也不會跨 rerun 出現。

測試注入點（產品呼叫端 `app_ui2.py` 一律零參數）：`transport`／`now`／`section`／`session`／`query_params`／`cookies`。
預設 transport 是真的 `RequestsTransport`（延遲到真的要送請求才建立）；假 transport 只存在於測試夾具目錄（本檔不 import 任何測試碼）。
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import streamlit as st

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import (
    HoldingRowView, HoldingsAuthState, HoldingsAuthView, HoldingsReadView,
)
from shared.ui2_contract.holdings_panel import HoldingsPanel
from src.data.portfolio import sheet_readonly_client as C

#: 本檔另外兩個私有 session key（與政策常數同風格：底線開頭、不含 `ui2`）。
_KEY_READ = "_holdings_ro_read"          # 最近一次成功讀取的 `HoldingsReadView`（AUTHORIZED）
_KEY_RELOAD = "_holdings_ro_reload"      # 使用者按了「重新讀取」（下一輪處理）
PRIVATE_KEYS = (P.SESSION_KEY_TOKENS, P.SESSION_KEY_STATE, P.SESSION_KEY_AUTH_VIEW, _KEY_READ, _KEY_RELOAD)

#: 回呼只讀這三個鍵。
_CALLBACK_READ_KEYS = ("code", "state", "error")
#: 處理後要從網址清掉的鍵（Google 回呼會夾帶 scope／authuser／prompt／hd；只清不讀）。
_CALLBACK_CLEAR_KEYS = ("code", "state", "error", "scope", "authuser", "prompt", "hd",
                        "error_description", "error_uri")

_UNSET = object()


# ════════════════════════════════════════════════════════════════════
# 小工具
# ════════════════════════════════════════════════════════════════════
def _load_section():
    """secrets 區段 → dict；沒有 secrets 檔／讀取失敗／區段缺 → None（＝未設定；⛔ 不因讀取失敗而啟用）。"""
    try:
        section = st.secrets.get(P.SECRETS_SECTION)
        return None if section is None else dict(section)
    except Exception:  # noqa: BLE001 — 無 secrets 檔／格式壞＝該來源不存在＝未設定（fail closed；不外傳訊息）
        return None


def _cookie_raw(cookies):
    try:
        source = st.context.cookies if cookies is None else cookies
        return source.get(P.XSRF_COOKIE_NAME)
    except Exception:  # noqa: BLE001 — 無 script run context／舊版無 st.context＝當作沒有 cookie（→ no_browser_binding，fail closed）
        return None


def _clear_callback_params(query) -> None:
    for key in _CALLBACK_CLEAR_KEYS:
        if key in query:
            del query[key]


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _drop_private_state(sess) -> None:
    for key in PRIVATE_KEYS:
        if key in sess:
            del sess[key]


def _unconfigured_panel() -> HoldingsPanel:
    return HoldingsPanel(HoldingsReadView(HoldingsAuthView(HoldingsAuthState.UNCONFIGURED)))


def _typed(sess, key, cls):
    value = sess.get(key)
    return value if isinstance(value, cls) else None


# ════════════════════════════════════════════════════════════════════
# 狀態轉移（全部只動 session 私有 key）
# ════════════════════════════════════════════════════════════════════
def _set_failure(sess, state: HoldingsAuthState, reason: str) -> None:
    sess[P.SESSION_KEY_AUTH_VIEW] = HoldingsAuthView(state, reason)


def _discard_tokens(sess, transport_fn, *, revoke: bool) -> None:
    """丟 token（可選：盡力撤銷；`revoke_token` 不丟例外）並清掉讀取結果。"""
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    if tokens is not None and revoke:
        C.revoke_token(tokens.access_token, transport_fn())
    for key in (P.SESSION_KEY_TOKENS, _KEY_READ, _KEY_RELOAD):
        if key in sess:
            del sess[key]


def _read_into_session(sess, cfg, transport_fn, now) -> None:
    """用 session 內的 token 對鎖定 Sheet 讀一次（**一個** GET）；結果只寫進 session。⛔ 不重試。"""
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    if tokens is None:
        return
    if _KEY_READ in sess:
        del sess[_KEY_READ]
    try:
        result = C.read_portfolio_sheet(tokens, cfg, transport_fn(), now=now)
    except C.SheetReadonlyError as exc:
        if exc.reason in P.REASONS_EXPIRED:                    # token 到期（本地）或 401 → 失效：丟 token（已失效，不必 revoke）
            _discard_tokens(sess, transport_fn, revoke=False)
            _set_failure(sess, HoldingsAuthState.EXPIRED, exc.reason)
        else:                                                   # 403／404／429／5xx／格式問題…→ 錯誤；token 保留供手動重讀
            _set_failure(sess, HoldingsAuthState.ERROR, exc.reason)
        return
    rows = []
    for record in result.records:
        try:
            rows.append(HoldingRowView(ticker=record["ticker"], lots=record.get("lots"),
                                       avg_price=record.get("avg_price")))
        except (KeyError, TypeError, ValueError):
            continue                                            # 不合契約的列：不顯示，且計入 rows_dropped（下方，⛔ 不靜默）
    sess[_KEY_READ] = HoldingsReadView(
        HoldingsAuthView(HoldingsAuthState.AUTHORIZED), rows=tuple(rows), rows_seen=result.rows_seen,
        rows_dropped=result.rows_seen - len(rows), read_at=_iso_utc(float(now())))
    if P.SESSION_KEY_AUTH_VIEW in sess:
        del sess[P.SESSION_KEY_AUTH_VIEW]


def _handle_callback(sess, cfg, params, cookies, transport_fn, now) -> None:
    code, state, error = C.interpret_callback(params)
    if code is None and state is None and error is None:
        return                                                  # 不是回呼
    _discard_tokens(sess, transport_fn, revoke=True)            # 新一輪授權：先丟舊 token（盡力撤銷）
    for key in (P.SESSION_KEY_AUTH_VIEW, P.SESSION_KEY_STATE):  # 舊失敗態與舊 nonce 作廢（nonce 不論成敗都已被消耗／不再使用）
        if key in sess:
            del sess[key]
    if error is not None:
        _set_failure(sess, HoldingsAuthState.ERROR, P.REASON_CALLBACK_ERROR)
        return
    binding = P.binding_hash_from_cookie(_cookie_raw(cookies))
    try:
        tokens = C.complete_authorization(cfg, code=code, state=state, binding_hash=binding,
                                          transport=transport_fn(), now=now)
    except C.SheetReadonlyError as exc:
        _set_failure(sess, HoldingsAuthState.ERROR, exc.reason)
        return
    sess[P.SESSION_KEY_TOKENS] = tokens
    _read_into_session(sess, cfg, transport_fn, now)            # 授權成功當下讀一次


def _current_view(sess) -> HoldingsReadView:
    """依 session 現況（已處理完回呼／重讀）組出要給畫面的 view。"""
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    failure = _typed(sess, P.SESSION_KEY_AUTH_VIEW, HoldingsAuthView)
    read = _typed(sess, _KEY_READ, HoldingsReadView)
    if tokens is not None and read is not None:
        return read
    if failure is not None:
        return HoldingsReadView(failure)
    return HoldingsReadView(HoldingsAuthView(HoldingsAuthState.LOGGED_OUT))


# ════════════════════════════════════════════════════════════════════
# 唯一入口
# ════════════════════════════════════════════════════════════════════
def run_holdings_readonly(*, transport=None, now=time.time, section=_UNSET, session=None,
                          query_params=None, cookies=None) -> HoldingsPanel:
    """每個 rerun 呼叫一次。回 `HoldingsPanel`（凍結；無 token）。參數都是**測試注入點**，產品呼叫端不傳。"""
    sess = st.session_state if session is None else session
    cfg, _why = C.parse_config(_load_section() if section is _UNSET else section)
    if cfg is None:
        _drop_private_state(sess)          # 旗標被關掉：不留殘存 token／讀取結果（不發 revoke：此路徑 0 網路）
        return _unconfigured_panel()

    def transport_fn():
        return transport if transport is not None else C.RequestsTransport()

    query = st.query_params if query_params is None else query_params
    params = {key: query.get(key) for key in _CALLBACK_READ_KEYS}
    if any(v is not None for v in params.values()):
        try:
            _handle_callback(sess, cfg, params, cookies, transport_fn, now)
        finally:
            _clear_callback_params(query)  # 成功或失敗都清：同一個授權碼不會被下一輪再處理

    # 手動重新讀取（使用者按了鈕；回呼本身沒有讀網路，網路只在這裡發生）
    if sess.get(_KEY_RELOAD):
        del sess[_KEY_RELOAD]
        if _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens) is not None:
            _read_into_session(sess, cfg, transport_fn, now)

    # token 本地到期（預留秒數）→ 失效（⛔ 不發請求）
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    if tokens is not None and float(now()) + P.TOKEN_EXPIRY_LEEWAY_SEC >= tokens.expires_at:
        _discard_tokens(sess, transport_fn, revoke=False)
        _set_failure(sess, HoldingsAuthState.EXPIRED, P.REASON_TOKEN_EXPIRED)
    # 不一致（有 token 卻既沒有讀取結果也沒有失敗紀錄）→ 丟 token 回未登入（fail closed；⛔ 猜一個狀態）
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    if tokens is not None and _typed(sess, _KEY_READ, HoldingsReadView) is None and _typed(
            sess, P.SESSION_KEY_AUTH_VIEW, HoldingsAuthView) is None:
        _discard_tokens(sess, transport_fn, revoke=True)

    view = _current_view(sess)
    has_tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens) is not None

    def on_reload() -> None:
        sess[_KEY_RELOAD] = True

    def on_logout() -> None:
        _discard_tokens(sess, transport_fn, revoke=True)
        for key in (P.SESSION_KEY_AUTH_VIEW, P.SESSION_KEY_STATE):
            if key in sess:
                del sess[key]

    if has_tokens:
        return HoldingsPanel(view, on_reload=on_reload, on_logout=on_logout)

    # 沒有 token → 給登入連結（一次性 nonce 綁瀏覽器；每個 rerun 延長 TTL）。讀不到瀏覽器綁定值 → fail closed：
    # 不給連結，並把「安全檢查未通過」類原因顯式帶出（⛔ 靜默沒有登入鈕）。
    binding = P.binding_hash_from_cookie(_cookie_raw(cookies))
    try:
        state_text = C.issue_login_state(binding, sess.get(P.SESSION_KEY_STATE))
    except C.SheetReadonlyError as exc:
        return HoldingsPanel(HoldingsReadView(HoldingsAuthView(HoldingsAuthState.ERROR, exc.reason)))
    sess[P.SESSION_KEY_STATE] = state_text
    return HoldingsPanel(view, login_url=C.build_authorize_url(cfg, state_text))
