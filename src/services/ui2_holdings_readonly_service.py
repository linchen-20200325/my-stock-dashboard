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
7. **（Phase 3）保留完整讀取結局**：每次讀取另把 `HoldingsReadRecord`（讀取結局＋原因碼＋**完整** `PortfolioReadTally`：列數、五種丟列計數、
   空白保留數、非有限值數、重複數；未去重、未排序、未預先過濾）放進 session 私有 key（`_KEY_RECORD`）。**畫面與 VM 不讀它**；
   用途是 #1312 契約 §4 規定的將來路徑（持股健檢 Lens 經 OneBrain 持股讀取快照）——P3 現在不保留的資訊日後拿不回來。
   ⛔ 本檔不 import adapter（既有零 caller 守衛負責）；對映只存在於測試。取用：`read_record(session)`。
   ⚠️ 未解：P3 沒有「選定組合名」概念（不憑空新增），計數涵蓋整張 `portfolios` 分頁的全部非空白列。

AUTHORIZING（授權中）說明（據實）
-------------------------------
登入鈕是 `st.link_button`（新分頁導向 Google），伺服器端**看不到**那一下點擊；回呼處理在**同一個 run 內同步完成**。
所以 `HoldingsAuthState.AUTHORIZING` 是契約內存在、VM 會處理的過渡態，但本流程**不會**把它存進 session、也不會跨 rerun 出現。

測試注入點（產品呼叫端 `app_ui2.py` 一律零參數）：`transport`／`now`／`section`／`session`／`query_params`／`cookies`。
預設 transport 是真的 `RequestsTransport`（延遲到真的要送請求才建立）；假 transport 只存在於測試夾具目錄（本檔不 import 任何測試碼）。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import streamlit as st

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import (
    HoldingRowView, HoldingsAuthState, HoldingsAuthView, HoldingsReadView,
)
from shared.ui2_contract.holdings_panel import HoldingsPanel
from shared.ui2_contract.holdings_read_outcome import (
    ALL_OUTCOMES, OUTCOME_EMPTY, OUTCOME_LOGIN_REQUIRED, OUTCOME_OK, OUTCOME_SCHEMA_MISMATCH, OUTCOMES_DATA_READ,
    OUTCOMES_NOT_PRODUCED, outcome_for_reason,
)
from src.data.portfolio import sheet_readonly_client as C

#: 本檔另外兩個私有 session key（與政策常數同風格：底線開頭、不含 `ui2`）。
_KEY_READ = "_holdings_ro_read"          # 最近一次成功讀取的 `HoldingsReadView`（AUTHORIZED）
_KEY_RELOAD = "_holdings_ro_reload"      # 使用者按了「重新讀取」（下一輪處理）
_KEY_RECORD = "_holdings_ro_record"      # 最近一次讀取（或失敗）的 `HoldingsReadRecord`（Phase 3；畫面不讀）
PRIVATE_KEYS = (P.SESSION_KEY_TOKENS, P.SESSION_KEY_STATE, P.SESSION_KEY_AUTH_VIEW, _KEY_READ, _KEY_RELOAD, _KEY_RECORD)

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
    """secrets 區段 → dict；**確實代表「未設定」的情形才回 None**（⛔ 不因讀取失敗而啟用）。

    回 None（不記 log：每個 rerun 都會走到，記了會洗版）只有這兩種（Streamlit 1.56.0／1.59.2 實測）：
    ① 區段不存在（`st.secrets.get` 回 None；有 secrets 檔但沒有 `[ui2_holdings_readonly]`）；
    ② 沒有任何 secrets 檔／目錄（`StreamlitSecretNotFoundError`，它是 `FileNotFoundError` 的子類）。
    ⛔ 其餘一律**不吞**，往上走 `_fail_closed_on_unexpected`（記原因碼＋類別名、回錯誤面板）：
    - secrets 檔存在但 TOML 壞掉：Streamlit 也丟 `StreamlitSecretNotFoundError`，但帶 `__cause__`（原 TOML 例外）→ 這不是「沒設定」，重新拋出；
    - 區段不是表格（例如寫成字串，`dict()` 丟 `ValueError`）、權限／IO 錯誤、其他非預期例外。
    """
    try:
        section = st.secrets.get(P.SECRETS_SECTION)
    except FileNotFoundError as exc:
        if exc.__cause__ is not None:       # 檔案存在但解析失敗（Streamlit 以 `from` 包 TOML 例外）＝真出錯，不是未設定
            raise
        return None                         # 沒有 secrets 檔＝該來源不存在＝未設定
    return None if section is None else dict(section)


def _cookie_raw(cookies):
    """瀏覽器綁定用的 `_streamlit_xsrf` cookie 原值；沒有該 cookie → None（→ 呼叫端走 no_browser_binding，fail closed）。

    ⛔ 不接例外：Streamlit 1.56.0／1.59.2 實測，`st.context.cookies` 在沒有 script run context 時回空 mapping（不丟），
    `.get` 對缺的鍵回 None（不丟）→ 沒有任何「合理而預期」的例外類別可以代表「沒有 cookie」。
    取得 cookie 本身出錯＝真出錯，交 `_fail_closed_on_unexpected`（不再與「沒有 cookie」混成同一個 None）。
    """
    source = st.context.cookies if cookies is None else cookies
    return source.get(P.XSRF_COOKIE_NAME)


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
# 讀取結局紀錄（Phase 3；L3 內部持有，畫面不讀）
# ════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class HoldingsReadRecord:
    """一次讀取（或讀取前就失敗）的完整結局。**不是畫面物件**；沒有 token 欄位。

    - `outcome`：`holdings_read_outcome` 詞彙（與資料層 `READ_*`／`READ_ERROR_*` 一一對得上、不得更粗）。
    - `reason_code`：`holdings_reasons` 原因碼；`ok`／`empty`（完成了資料讀取）為 None，其餘必須有且與 `outcome` 對映一致。
    - `tally`：**完整**的 `PortfolioReadTally`（`ok`／`empty`：資料層等價計數；`schema_mismatch`：非 ok 狀態、計數全為 UNKNOWN；其餘 None）。
      ⛔ 任何非 `ok`／`empty` 的結局都**沒有**列、**沒有**計數＝未知不是 0；永遠不產生 `[]` 當成零持股。repr 不印它（含私人持股）。
    - `portfolio_name_count`／`unnamed_rows`：只在完成資料讀取時有值；**只是揭露**（本階段沒有選定組合名，⛔ 不依組合名篩選）。
      `portfolio_name_count` 是「可顯示列」涉及的相異組合名數。
    ⚠️ `empty`（整張空表）與 `ok` 且 `tally.raw == 0`（只有表頭）**分開記錄**；兩者對 adapter 的哪個結局，契約 §C-1 待裁示，本檔不決定。
    """

    outcome: str
    reason_code: "str | None" = None
    tally: "C.PortfolioReadTally | None" = field(default=None, repr=False)
    portfolio_name_count: "int | None" = None
    unnamed_rows: "int | None" = None

    def __post_init__(self) -> None:
        if self.outcome not in ALL_OUTCOMES or self.outcome in OUTCOMES_NOT_PRODUCED:
            raise ValueError("HoldingsReadRecord.outcome 必須是 P3 會產生的結局詞彙")
        if self.outcome in OUTCOMES_DATA_READ:
            if self.reason_code is not None:
                raise ValueError("完成資料讀取的結局不得帶原因碼")
            if not isinstance(self.tally, C.PortfolioReadTally) or self.tally.status != "ok":
                raise ValueError("ok／empty 結局必須帶 ok 狀態的計數")
            if self.outcome == OUTCOME_EMPTY and self.tally.raw != 0:
                raise ValueError("empty（整張空表）的計數必須是 0 列")
            if not all(isinstance(v, int) and not isinstance(v, bool) and v >= 0
                       for v in (self.portfolio_name_count, self.unnamed_rows)):
                raise ValueError("ok／empty 結局必須帶非負的組合名數與無名列數")
            return
        if self.reason_code is None or outcome_for_reason(self.reason_code) != self.outcome:
            raise ValueError("非資料讀取結局必須帶與結局對映一致的原因碼")
        if self.portfolio_name_count is not None or self.unnamed_rows is not None:
            raise ValueError("非資料讀取結局不得帶組合名數或無名列數（未知不是 0）")
        if self.outcome == OUTCOME_SCHEMA_MISMATCH:
            if not isinstance(self.tally, C.PortfolioReadTally) or self.tally.status == "ok" or self.tally.raw is not None:
                raise ValueError("schema_mismatch 必須帶非 ok 狀態、計數全為 UNKNOWN 的 tally")
        elif self.tally is not None:
            raise ValueError("只有資料讀取結局與 schema_mismatch 可以帶 tally")


def _failure_record(reason: str) -> HoldingsReadRecord:
    outcome = outcome_for_reason(reason)
    return HoldingsReadRecord(outcome, reason, C.schema_mismatch_tally() if outcome == OUTCOME_SCHEMA_MISMATCH else None)


def _success_record(result: "C.SheetReadResult") -> HoldingsReadRecord:
    outcome = OUTCOME_EMPTY if result.header_state == "empty" else OUTCOME_OK
    return HoldingsReadRecord(outcome, None, result.tally, portfolio_name_count=len(result.portfolio_names),
                              unnamed_rows=result.unnamed_rows)


def read_record(session=None) -> "HoldingsReadRecord | None":
    """目前 session 的讀取結局紀錄；沒有（從未在已設定狀態下跑過）→ None。尚未登入 → `login_required`（原因 `logged_out`）。

    目前 0 個 production caller（#1312 契約 §4：將來由持股健檢 Lens 經 OneBrain 持股讀取快照取用；轉換只在測試）。
    """
    sess = st.session_state if session is None else session
    rec = _typed(sess, _KEY_RECORD, HoldingsReadRecord)
    if rec is not None:
        return rec
    if sess.get(P.SESSION_KEY_STATE) is not None:
        return _failure_record(P.REASON_LOGGED_OUT)
    return None


# ════════════════════════════════════════════════════════════════════
# 狀態轉移（全部只動 session 私有 key）
# ════════════════════════════════════════════════════════════════════
def _set_failure(sess, state: HoldingsAuthState, reason: str) -> None:
    sess[P.SESSION_KEY_AUTH_VIEW] = HoldingsAuthView(state, reason)
    sess[_KEY_RECORD] = _failure_record(reason)                 # 與畫面同一個原因碼；結局由 `OUTCOME_BY_REASON` 決定（不得更粗）


def _discard_tokens(sess, transport_fn, *, revoke: bool) -> None:
    """丟 token（可選：盡力撤銷；`revoke_token` 不丟例外）並清掉讀取結果。"""
    tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
    if tokens is not None and revoke:
        C.revoke_token(tokens.access_token, transport_fn())
    for key in (P.SESSION_KEY_TOKENS, _KEY_READ, _KEY_RELOAD, _KEY_RECORD):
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
    sess[_KEY_RECORD] = _success_record(result)                 # 完整計數（不去重、不排序、不預先過濾）；畫面不讀
    if P.SESSION_KEY_AUTH_VIEW in sess:
        del sess[P.SESSION_KEY_AUTH_VIEW]


def _reset_for_new_authorization(sess, transport_fn) -> None:
    """（只在回呼的 state 已驗證通過後呼叫）新一輪授權：丟舊 token（盡力撤銷）、清舊失敗態與舊 nonce／紀錄。"""
    _discard_tokens(sess, transport_fn, revoke=True)
    for key in (P.SESSION_KEY_AUTH_VIEW, P.SESSION_KEY_STATE, _KEY_RECORD):  # 舊失敗態與舊 nonce 作廢（nonce 不論成敗都已被消耗／不再使用）
        if key in sess:
            del sess[key]


def _reject_unverified_callback(sess, reason: str, *, error_param: bool = False) -> None:
    """回呼的 state **沒有**通過驗證（偽造／重放／別的瀏覽器／缺參數）。

    ⛔ 不得動既有授權：已授權（有 token）的 session 一律**原封保留**（token、讀取結果、紀錄都不動）——
    否則任何人貼一條 `?code=x&state=ro1.forged` 連結就能把使用者登出（也等於替攻擊者消耗掉使用者的 session）。
    L1 已把原因碼寫進 log。尚未授權的 session 才顯示失敗態（沒有東西可保留；沿用既有畫面與原因碼）。
    """
    if _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens) is not None:
        return
    for key in (P.SESSION_KEY_AUTH_VIEW, P.SESSION_KEY_STATE, _KEY_RECORD):
        if key in sess:
            del sess[key]
    _set_failure(sess, HoldingsAuthState.ERROR, P.REASON_CALLBACK_ERROR if error_param else reason)


def _handle_callback(sess, cfg, params, cookies, transport_fn, now) -> None:
    code, state, error = C.interpret_callback(params)
    if code is None and state is None and error is None:
        return                                                  # 不是回呼
    binding = P.binding_hash_from_cookie(_cookie_raw(cookies))
    if error is not None:                                       # Google 的拒絕回呼（帶 ?error=；通常也帶 state）
        try:
            C.consume_callback_state(state=state, binding_hash=binding)
        except C.SheetReadonlyError as exc:                     # state 缺／不對：不能證明這是我們發出去的授權 → 不動既有授權
            _reject_unverified_callback(sess, exc.reason, error_param=True)
            return
        _reset_for_new_authorization(sess, transport_fn)
        _set_failure(sess, HoldingsAuthState.ERROR, P.REASON_CALLBACK_ERROR)
        return
    try:
        C.verify_callback(code=code, state=state, binding_hash=binding)   # 第一道關：參數形狀＋state（nonce 一次性、綁瀏覽器）
    except C.SheetReadonlyError as exc:
        _reject_unverified_callback(sess, exc.reason)
        return
    _reset_for_new_authorization(sess, transport_fn)            # 驗證通過**之後**才丟舊 token
    try:
        tokens = C.exchange_and_verify(cfg, code=code, transport=transport_fn(), now=now)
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


def _fail_closed(session, transport, exc: BaseException) -> HoldingsPanel:
    """沒預期到的例外 → fail closed：丟 token＋盡力撤銷、清掉私有狀態、回「錯誤」面板。⛔ 不上拋、⛔ 不記例外訊息（只記原因碼＋類別名，由 L1 寫）。

    這支本身也不得丟例外（它是最後一道防線，`app_ui2.py` 無保護地呼叫整個入口）：每一步各自接住自己的失敗（只記固定步驟碼＋例外類別名，由 L1 `report_failsafe_step_failure` 寫；不上拋、不記訊息）。
    """
    try:
        C.report_unexpected_failure(exc)
    except Exception as report_exc:  # noqa: BLE001 — 兜底路徑不得再丟；改記「這一步失敗」（只有步驟碼＋類別名，由 L1 寫）
        C.report_failsafe_step_failure(P.FAILSAFE_STEP_REPORT, report_exc)
    try:
        sess = st.session_state if session is None else session
        tokens = _typed(sess, P.SESSION_KEY_TOKENS, C.HoldingsReadonlyTokens)
        if tokens is not None:
            try:
                C.revoke_token(tokens.access_token, transport if transport is not None else C.RequestsTransport())
            except Exception as revoke_exc:  # noqa: BLE001 — 盡力撤銷；失敗不阻擋丟棄（只記步驟碼＋類別名）
                C.report_failsafe_step_failure(P.FAILSAFE_STEP_REVOKE, revoke_exc)
        _drop_private_state(sess)
        _set_failure(sess, HoldingsAuthState.ERROR, P.REASON_UNEXPECTED_ERROR)   # 下一輪仍看得到「錯誤」＋可再登入（沒有 token）
    except Exception as session_exc:  # noqa: BLE001 — session 都碰不了就只回面板（只記步驟碼＋類別名）
        C.report_failsafe_step_failure(P.FAILSAFE_STEP_SESSION, session_exc)
    return HoldingsPanel(HoldingsReadView(HoldingsAuthView(HoldingsAuthState.ERROR, P.REASON_UNEXPECTED_ERROR)))


def _fail_closed_on_unexpected(fn):
    """入口的最後防線（decorator；入口函式本體與簽章不變）。

    `app_ui2.py` 無保護地呼叫入口，爆炸半徑是整個 UI2。內部任何非預期的 `Exception`（例如不可信回應造成的
    `OverflowError`）一律在此接住 → `_fail_closed`（丟 token＋盡力撤銷＋回「錯誤」面板），**不上拋**。
    `BaseException`（`KeyboardInterrupt`／Streamlit 的 rerun／stop 控制流程）不接，照常往外傳。
    入口一律以關鍵字參數呼叫（簽章是 keyword-only）。
    """
    def guarded(**kwargs):
        try:
            return fn(**kwargs)
        except Exception as exc:  # noqa: BLE001 — 刻意的最後防線
            return _fail_closed(kwargs.get("session"), kwargs.get("transport"), exc)
    guarded.__name__, guarded.__doc__, guarded.__wrapped__ = fn.__name__, fn.__doc__, fn
    return guarded


# ════════════════════════════════════════════════════════════════════
# 唯一入口
# ════════════════════════════════════════════════════════════════════
@_fail_closed_on_unexpected
def run_holdings_readonly(*, transport=None, now=time.time, section=_UNSET, session=None,
                          query_params=None, cookies=None) -> HoldingsPanel:
    """每個 rerun 呼叫一次。回 `HoldingsPanel`（凍結；無 token）。參數都是**測試注入點**，產品呼叫端不傳。

    非預期的 `Exception` 由 `_fail_closed_on_unexpected` 接住（fail closed；見該 decorator）。
    """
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
        for key in (P.SESSION_KEY_AUTH_VIEW, P.SESSION_KEY_STATE, _KEY_RECORD):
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
        sess[_KEY_RECORD] = _failure_record(exc.reason)         # 與畫面同一個原因碼（`no_browser_binding`→ auth_failed）
        return HoldingsPanel(HoldingsReadView(HoldingsAuthView(HoldingsAuthState.ERROR, exc.reason)))
    sess[P.SESSION_KEY_STATE] = state_text
    if view.auth.state is HoldingsAuthState.LOGGED_OUT and _KEY_RECORD in sess:
        del sess[_KEY_RECORD]                                   # 純「尚未登入」沒有失敗紀錄；`read_record` 以 `logged_out` 推得
    return HoldingsPanel(view, login_url=C.build_authorize_url(cfg, state_text))

