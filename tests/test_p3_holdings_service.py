"""P3 個人持股唯讀接入 Phase 2 —— L3 編排 `run_holdings_readonly()` 行為測試（假 transport；零網路）。

涵蓋規格守衛：9（兩個隔離的假 session）、11（CSRF 負控＋擁有者負控）、14（旗標關／secret 缺 → UNCONFIGURED、0 次網路、無登入鈕）。
全部用 `tests/fixtures/sheet_readonly_fake_transport.py` 的合成值；沒有真帳號、真 Sheet、真 secrets。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import dataclasses
import json
import logging
import urllib.parse

import pytest
import streamlit as st

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from shared.ui2_contract.holdings_panel import HoldingsPanel
from src.data.portfolio import sheet_readonly_client as C
from src.services import ui2_holdings_readonly_service as SVC
from tests.fixtures.sheet_readonly_fake_transport import (
    HEADER_ROW, SECRETS_SECTION_OK, SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_SECRET, SYNTH_CODE, SYNTH_NOW, SYNTH_OWNER_EMAIL,
    SYNTH_SHEET_ID, FakeTransport, make_id_token, ok, token_body,
)

VALUES_PREFIX = P.URL_SHEETS_VALUES_PREFIX
SHEET_VALUES = [HEADER_ROW, ["台積電", "2330", "3", "600.5", ""], ["元大50", "0050", "", "150", ""]]


def cookie_for(token: bytes, mask: bytes = b"\x01\x02\x03\x04") -> str:
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(token))
    return f"2|{mask.hex()}|{masked.hex()}|1700000000"


class Browser:
    """一個假瀏覽器分頁＝一個 session dict＋一份 query＋一個 cookie（全部都是測試注入物；不碰真 st.session_state）。"""

    def __init__(self, tag: str = "A", clock: float = SYNTH_NOW) -> None:
        self.session: dict = {}
        self.query: dict = {}
        self.cookies = {P.XSRF_COOKIE_NAME: cookie_for(f"synthetic-browser-{tag}".encode())}
        self.clock = clock

    def now(self) -> float:
        return self.clock

    def run(self, transport: FakeTransport, section=SECRETS_SECTION_OK) -> HoldingsPanel:
        return SVC.run_holdings_readonly(transport=transport, now=self.now, section=section, session=self.session,
                                         query_params=self.query, cookies=self.cookies)

    def state_of(self, panel: HoldingsPanel) -> str:
        return urllib.parse.parse_qs(urllib.parse.urlparse(panel.login_url).query)["state"][0]

    def callback(self, state: str, code: str = SYNTH_CODE, **extra) -> None:
        self.query.update({"code": code, "state": state, **extra})


def transport(*, values=SHEET_VALUES, token=None, sheet_status: int = 200) -> FakeTransport:
    t = FakeTransport()
    t.route("POST", P.URL_TOKEN, ok(token if token is not None else token_body()))
    t.route("POST", P.URL_REVOKE, C.HttpResponse(200, "{}"))
    if sheet_status == 200:
        t.route("GET", VALUES_PREFIX, ok({"values": values}))
    else:
        t.route("GET", VALUES_PREFIX, C.HttpResponse(sheet_status, "{}"))
    return t


def login(browser: Browser, t: FakeTransport) -> HoldingsPanel:
    """未登入畫面 → 取得登入連結 → 模擬 Google 帶 code/state 導回 → 再跑一次。回傳回呼處理後的 panel。"""
    first = browser.run(t)
    assert first.login_url and first.read.auth.state in (S.LOGGED_OUT, S.ERROR, S.EXPIRED)     # 失敗後的畫面仍帶登入連結
    browser.callback(browser.state_of(first))
    return browser.run(t)


def methods(t: FakeTransport) -> list[str]:
    return [f"{c.method} {c.url.split('?')[0]}" for c in t.calls]


# ════════════════════════════════════════════════════════════════════
# 守衛 14：旗標關／secret 缺 → UNCONFIGURED、0 次網路、無登入鈕、不碰 query／session
# ════════════════════════════════════════════════════════════════════
UNCONFIGURED_SECTIONS = [
    None, {}, {**SECRETS_SECTION_OK, "enabled": False}, {**SECRETS_SECTION_OK, "enabled": "false"},
    {k: v for k, v in SECRETS_SECTION_OK.items() if k != "enabled"},
    {k: v for k, v in SECRETS_SECTION_OK.items() if k != "client_secret"},
    {k: v for k, v in SECRETS_SECTION_OK.items() if k != "sheet_id"},
    {**SECRETS_SECTION_OK, "sheet_id": "bad id!"}, {**SECRETS_SECTION_OK, "redirect_uri": "http://evil.invalid/"},
    "not a mapping",
]


@pytest.mark.parametrize("section", UNCONFIGURED_SECTIONS, ids=lambda s: repr(s)[:40])
def test_guard14_flag_off_or_secret_missing_is_unconfigured_zero_network_no_login(section):
    b = Browser()
    b.query.update({"code": "x", "state": "y", "keep": "z"})        # 即使網址剛好有回呼參數也不准碰
    t = FakeTransport()
    panel = b.run(t, section=section)
    assert panel.read.auth.state is S.UNCONFIGURED and not panel.configured
    assert panel.login_url is None and panel.on_reload is None and panel.on_logout is None
    assert t.calls == []                                                          # 0 次網路
    assert b.query == {"code": "x", "state": "y", "keep": "z"}                    # 不碰 query
    assert b.session == {}                                                        # 不寫 session
    assert panel.read.rows == () and panel.read.rows_seen == 0


def test_guard14_default_secrets_lookup_failure_means_unconfigured(monkeypatch):
    class Boom:
        def get(self, *_a, **_k):
            raise FileNotFoundError("no secrets file")

    monkeypatch.setattr(st, "secrets", Boom(), raising=False)
    assert SVC._load_section() is None
    t = FakeTransport()
    b = Browser()
    panel = SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query, cookies=b.cookies)
    assert panel.read.auth.state is S.UNCONFIGURED and t.calls == [] and panel.login_url is None


def test_guard14_turning_the_flag_off_drops_leftover_private_state_with_zero_network():
    b = Browser()
    t = transport()
    assert login(b, t).read.auth.state is S.AUTHORIZED
    assert any(k in b.session for k in SVC.PRIVATE_KEYS)
    t2 = FakeTransport()
    panel = b.run(t2, section={**SECRETS_SECTION_OK, "enabled": False})
    assert panel.read.auth.state is S.UNCONFIGURED and t2.calls == []
    assert not any(k in b.session for k in SVC.PRIVATE_KEYS)


# ════════════════════════════════════════════════════════════════════
# 已設定、未登入
# ════════════════════════════════════════════════════════════════════
def test_logged_out_gives_login_link_only_and_makes_no_request():
    b = Browser()
    t = FakeTransport()
    panel = b.run(t)
    assert panel.read.auth.state is S.LOGGED_OUT and t.calls == []
    assert panel.on_reload is None and panel.on_logout is None
    q = urllib.parse.urlparse(panel.login_url)
    assert f"{q.scheme}://{q.netloc}{q.path}" == P.URL_AUTHORIZE
    params = urllib.parse.parse_qs(q.query)
    assert params["scope"] == [" ".join(P.REQUESTED_SCOPES)]
    assert params["access_type"] == ["online"] and params["include_granted_scopes"] == ["false"]
    assert params["state"][0].startswith(P.STATE_PREFIX)
    for needle in (SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID):
        assert needle not in panel.login_url
    assert all(k.startswith("_") and "ui2" not in k for k in b.session)           # 私有 key，不是 ui2_ 前綴


def test_login_state_is_stable_across_reruns_not_a_new_nonce_every_time():
    b = Browser()
    t = FakeTransport()
    assert b.state_of(b.run(t)) == b.state_of(b.run(t))


def test_missing_xsrf_cookie_fails_closed_with_visible_reason_and_no_login_link():
    b = Browser()
    b.cookies = {}
    t = FakeTransport()
    panel = b.run(t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_NO_BROWSER_BINDING
    assert panel.login_url is None and t.calls == []


# ════════════════════════════════════════════════════════════════════
# 正常流程：授權 → 讀一次 → 之後零網路 → 手動重讀 → 登出
# ════════════════════════════════════════════════════════════════════
def test_happy_path_one_token_post_one_get_then_no_network_until_manual_reload():
    b = Browser()
    t = transport()
    panel = login(b, t)
    assert panel.read.auth.state is S.AUTHORIZED and panel.login_url is None
    assert [(r.ticker, r.lots, r.avg_price) for r in panel.read.rows] == [("2330", 3.0, 600.5), ("0050", None, 150.0)]
    assert panel.read.rows_seen == 2 and panel.read.rows_dropped == 0
    assert methods(t) == [f"POST {P.URL_TOKEN}", f"GET {C._build_url(SYNTH_SHEET_ID)}"]
    assert b.query == {}                                                           # 回呼參數已清
    for _ in range(3):                                                             # 任意次 rerun：零新請求
        assert b.run(t).read.rows == panel.read.rows
    assert len(t.calls) == 2
    b.run(t).on_reload()                                                           # 按「重新讀取」
    assert len(t.calls) == 2                                                       # 按鈕本身不送請求（下一輪才讀）
    assert b.run(t).read.auth.state is S.AUTHORIZED
    assert len(t.calls) == 3 and t.calls[-1].method == "GET"
    b.run(t)
    assert len(t.calls) == 3                                                       # 重讀只發生一次


def test_callback_never_triggers_a_rerun(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("st.rerun 被呼叫")

    monkeypatch.setattr(st, "rerun", boom, raising=False)
    b = Browser()
    assert login(b, transport()).read.auth.state is S.AUTHORIZED


def test_logout_drops_tokens_revokes_best_effort_and_returns_to_logged_out():
    b = Browser()
    t = transport()
    panel = login(b, t)
    panel.on_logout()
    assert not any(k in b.session for k in (P.SESSION_KEY_TOKENS, SVC._KEY_READ))
    assert t.calls[-1].method == "POST" and t.calls[-1].url == P.URL_REVOKE
    assert t.calls[-1].form == {"token": SYNTH_ACCESS_TOKEN}
    after = b.run(t)
    assert after.read.auth.state is S.LOGGED_OUT and after.login_url and after.read.rows == ()


def test_logout_survives_revoke_failure():
    b = Browser()
    t = transport()
    panel = login(b, t)
    t._routes = [r for r in t._routes if r[1] != P.URL_REVOKE] + [("POST", P.URL_REVOKE, [OSError(SYNTH_ACCESS_TOKEN)])]
    panel.on_logout()
    assert P.SESSION_KEY_TOKENS not in b.session
    assert b.run(t).read.auth.state is S.LOGGED_OUT


def test_panel_and_views_never_carry_the_token():
    b = Browser()
    panel = login(b, transport())
    for obj in (panel, panel.read, panel.read.auth):
        assert SYNTH_ACCESS_TOKEN not in repr(obj)
        assert not any("token" in f.name for f in dataclasses.fields(obj) if f.name not in ("reason_code",))
    assert not any(isinstance(getattr(panel, f.name), C.HoldingsReadonlyTokens) for f in dataclasses.fields(panel))


def test_dropped_rows_are_reported_not_silent():
    b = Browser()
    values = SHEET_VALUES + [["壞列", "9999", "-5", "10", ""]]                   # lots 為負 → 不合契約 → 被丟棄並計數
    panel = login(b, transport(values=values))
    assert panel.read.auth.state is S.AUTHORIZED
    assert panel.read.rows_seen - panel.read.rows_dropped == len(panel.read.rows) == 2
    assert panel.read.rows_dropped >= 1


def test_empty_sheet_is_authorized_with_zero_rows():
    panel = login(Browser(), transport(values=[HEADER_ROW]))
    assert panel.read.auth.state is S.AUTHORIZED and panel.read.rows == () and panel.read.rows_seen == 0


# ════════════════════════════════════════════════════════════════════
# 守衛 11：CSRF 負控
# ════════════════════════════════════════════════════════════════════
def _assert_rejected(b: Browser, t: FakeTransport, panel: HoldingsPanel, reason: "str | tuple" = P.REASON_CSRF_REJECTED,
                     since: int = 0):
    reasons = (reason,) if isinstance(reason, str) else reason
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code in reasons
    assert panel.read.rows == ()
    assert not any(c.url == P.URL_TOKEN for c in t.calls[since:])                  # 沒拿 code 去換 token
    assert not any(c.method == "GET" for c in t.calls[since:])                     # 沒讀 Sheet
    assert P.SESSION_KEY_TOKENS not in b.session
    for key in ("code", "state"):
        assert key not in b.query                                                  # 回呼參數一律清掉


def test_csrf_unknown_state_is_rejected_before_any_network():
    b = Browser()
    t = transport()
    b.run(t)
    b.callback(P.STATE_PREFIX + "never-issued-state-value")
    _assert_rejected(b, t, b.run(t))
    assert t.calls == []


def test_csrf_state_cannot_be_replayed():
    b = Browser()
    t = transport()
    first = b.run(t)
    state = b.state_of(first)
    b.callback(state)
    assert b.run(t).read.auth.state is S.AUTHORIZED
    n = len(t.calls)
    b.run(t).on_logout()
    n_after_logout = len(t.calls)
    b.callback(state)                                                              # 同一個 state 再來一次
    _assert_rejected(b, t, b.run(t), since=n_after_logout)
    assert len(t.calls) == n_after_logout and n_after_logout > n                   # 重放沒有多打任何請求（登出的 revoke 在 n 之後）


def test_csrf_state_issued_to_another_browser_is_rejected():
    victim, attacker = Browser("victim"), Browser("attacker")
    t = transport()
    attacker_state = attacker.state_of(attacker.run(t))
    victim.run(t)
    victim.callback(attacker_state)                                                # 攻擊者把自己的 state／code 塞給受害者
    _assert_rejected(victim, t, victim.run(t))
    assert t.calls == []


def test_csrf_cookie_missing_at_callback_is_rejected():
    b = Browser()
    t = transport()
    state = b.state_of(b.run(t))
    b.cookies = {}
    b.callback(state)
    _assert_rejected(b, t, b.run(t), reason=(P.REASON_CSRF_REJECTED, P.REASON_NO_BROWSER_BINDING))
    assert t.calls == []


def test_csrf_garbled_cookie_at_callback_is_rejected():
    b = Browser()
    t = transport()
    state = b.state_of(b.run(t))
    b.cookies = {P.XSRF_COOKIE_NAME: "garbage"}
    b.callback(state)
    _assert_rejected(b, t, b.run(t), reason=(P.REASON_CSRF_REJECTED, P.REASON_NO_BROWSER_BINDING))


def test_csrf_missing_or_foreign_state_and_code_only_are_rejected():
    for query in ({"code": SYNTH_CODE}, {"code": SYNTH_CODE, "state": "plain-state-without-prefix"},
                  {"state": P.STATE_PREFIX + "x"}, {"code": SYNTH_CODE, "state": ""}):
        b = Browser()
        t = transport()
        b.run(t)
        b.query.update(query)
        panel = b.run(t)
        assert panel.read.auth.state is S.ERROR and panel.read.rows == ()
        assert not any(c.url == P.URL_TOKEN for c in t.calls)
        assert all(k not in b.query for k in ("code", "state"))


def test_provider_error_param_is_shown_as_a_fixed_category_without_echoing_it():
    b = Browser()
    t = transport()
    b.run(t)
    b.query.update({"error": "access_denied<script>", "error_description": "secret details", "scope": "x"})
    panel = b.run(t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_CALLBACK_ERROR
    assert b.query == {} and t.calls == []
    assert "script" not in repr(panel) and "secret details" not in repr(panel)
    assert panel.login_url                                                          # 失敗後仍可再登入（新 nonce）


# ════════════════════════════════════════════════════════════════════
# 守衛 11：擁有者／scope／id_token 負控（同一條 L3 流程）
# ════════════════════════════════════════════════════════════════════
OWNER_NEGATIVES = [
    ("not_owner", token_body(id_token=make_id_token(email="intruder@example.invalid")), P.REASON_NOT_OWNER),
    ("email_unverified", token_body(id_token=make_id_token(email_verified=False)), P.REASON_ID_TOKEN_INVALID),
    ("email_missing", token_body(id_token=make_id_token(email=None)), P.REASON_NOT_OWNER),   # 沒有 email ＝ 不是擁有者（fail closed）
    ("wrong_aud", token_body(id_token=make_id_token(aud="someone-else.apps.invalid")), P.REASON_ID_TOKEN_INVALID),
    ("wrong_iss", token_body(id_token=make_id_token(iss="https://evil.invalid")), P.REASON_ID_TOKEN_INVALID),
    ("expired_id_token", token_body(id_token=make_id_token(exp=int(SYNTH_NOW) - 5)), P.REASON_ID_TOKEN_INVALID),
    ("write_scope", token_body(scope="https://www.googleapis.com/auth/spreadsheets openid email"), P.REASON_SCOPE_MISMATCH),
    ("extra_scope", token_body(scope="https://www.googleapis.com/auth/spreadsheets.readonly openid email "
                                     "https://www.googleapis.com/auth/drive.readonly"), P.REASON_SCOPE_MISMATCH),
    ("refresh_token", token_body(refresh_token="SYNTHETIC_REFRESH_TOKEN"), P.REASON_UNEXPECTED_GRANT),
]


@pytest.mark.parametrize("name,body,reason", OWNER_NEGATIVES, ids=[n for n, _, _ in OWNER_NEGATIVES])
def test_guard11_owner_scope_and_id_token_negatives_keep_no_token_read_nothing_and_revoke(name, body, reason):
    b = Browser()
    t = transport(token=body)
    panel = login(b, t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == reason
    assert panel.read.rows == () and P.SESSION_KEY_TOKENS not in b.session and SVC._KEY_READ not in b.session
    assert not any(c.method == "GET" for c in t.calls)                              # 沒有讀 Sheet
    assert any(c.url == P.URL_REVOKE for c in t.calls)                              # 已盡力撤銷
    assert panel.login_url and panel.on_logout is None                              # 可再登入；沒有登出／重讀鈕（沒有 token）


# ════════════════════════════════════════════════════════════════════
# 到期／失效／錯誤（不重試）
# ════════════════════════════════════════════════════════════════════
def test_local_expiry_with_sixty_second_leeway_sends_nothing_and_drops_the_token():
    b = Browser()
    t = transport()
    login(b, t)
    expires_at = b.session[P.SESSION_KEY_TOKENS].expires_at
    n = len(t.calls)
    b.clock = expires_at - P.TOKEN_EXPIRY_LEEWAY_SEC - 1                            # 還沒進入預留區 → 仍有效
    assert b.run(t).read.auth.state is S.AUTHORIZED
    b.clock = expires_at - P.TOKEN_EXPIRY_LEEWAY_SEC                                # 剛好進入預留區 → 失效
    panel = b.run(t)
    assert panel.read.auth.state is S.EXPIRED and panel.read.auth.reason_code == P.REASON_TOKEN_EXPIRED
    assert panel.read.rows == () and P.SESSION_KEY_TOKENS not in b.session
    assert len(t.calls) == n                                                        # 沒有任何新請求
    assert panel.login_url and panel.on_reload is None


def test_http_401_on_reload_is_expired_and_token_is_dropped():
    b = Browser()
    t = transport()
    panel = login(b, t)
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, C.HttpResponse(401, "{}"))]
    panel.on_reload()
    after = b.run(t)
    assert after.read.auth.state is S.EXPIRED and P.SESSION_KEY_TOKENS not in b.session and after.login_url
    assert sum(c.method == "GET" for c in t.calls) == 2                             # 一次授權後讀、一次重讀；沒有重試


@pytest.mark.parametrize("status,reason", [(403, P.REASON_HTTP_403), (404, P.REASON_HTTP_404),
                                           (429, P.REASON_HTTP_429), (500, P.REASON_HTTP_5XX), (503, P.REASON_HTTP_5XX)])
def test_http_failures_are_error_keep_token_for_manual_reload_and_never_retry(status, reason):
    b = Browser()
    t = transport(sheet_status=status)
    panel = login(b, t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == reason
    assert panel.read.rows == () and P.SESSION_KEY_TOKENS in b.session             # token 保留（使用者可手動重讀）
    assert panel.on_reload and panel.on_logout and panel.login_url is None
    for _ in range(3):
        b.run(t)
    assert sum(c.method == "GET" for c in t.calls) == 1                             # rerun 不重試
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, ok({"values": SHEET_VALUES}))]
    panel.on_reload()
    assert b.run(t).read.auth.state is S.AUTHORIZED                                 # 手動重讀恢復


def test_network_exception_on_read_is_error_with_fixed_reason():
    b = Browser()
    t = transport()
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, [ConnectionError(SYNTH_ACCESS_TOKEN)])]
    panel = login(b, t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_NETWORK
    assert SYNTH_ACCESS_TOKEN not in repr(panel)


# ════════════════════════════════════════════════════════════════════
# 守衛 9：兩個隔離的假 session
# ════════════════════════════════════════════════════════════════════
def test_guard9_two_sessions_are_fully_isolated():
    a, b = Browser("A"), Browser("B")
    ta = transport(token=token_body(access_token="SYNTHETIC_ACCESS_TOKEN_OF_SESSION_A_xx"))
    tb = transport(values=[HEADER_ROW, ["乙", "1101", "9", "40", ""]],
                   token=token_body(access_token="SYNTHETIC_ACCESS_TOKEN_OF_SESSION_B_xx"))
    assert login(a, ta).read.auth.state is S.AUTHORIZED
    pb = b.run(tb)                                                                   # B 完全不受 A 影響
    assert pb.read.auth.state is S.LOGGED_OUT and pb.read.rows == () and tb.calls == []
    assert set(b.session) <= {P.SESSION_KEY_STATE}
    assert b.state_of(pb) != a.session.get(P.SESSION_KEY_STATE)
    b.callback(a.session.get(P.SESSION_KEY_STATE) or "x")                           # B 拿不到 A 的 state（A 已消耗，且綁不同 cookie）
    assert b.run(tb).read.auth.state is S.ERROR and tb.calls == []
    pb2 = login(b, tb)
    assert [r.ticker for r in pb2.read.rows] == ["1101"]
    assert [r.ticker for r in a.run(ta).read.rows] == ["2330", "0050"]               # A 的列沒被 B 覆蓋
    assert a.session[P.SESSION_KEY_TOKENS].access_token != b.session[P.SESSION_KEY_TOKENS].access_token
    pa = a.run(ta)
    pa.on_logout()                                                                   # A 登出不影響 B
    assert b.run(tb).read.auth.state is S.AUTHORIZED and a.run(ta).read.auth.state is S.LOGGED_OUT
    assert not any(c.form.get("token") == b.session[P.SESSION_KEY_TOKENS].access_token for c in ta.calls)


def test_guard9_service_module_keeps_no_global_state():
    def snapshot():
        return {k: json.dumps(v, default=repr, sort_keys=True) for k, v in vars(SVC).items()
                if isinstance(v, (dict, list, set)) and not k.startswith("__")}

    before = snapshot()
    b = Browser()
    t = transport()
    login(b, t).on_logout()
    b.run(t)
    assert snapshot() == before
    assert not any(isinstance(v, (C.HoldingsReadonlyTokens, HoldingsPanel, H.HoldingsReadView))
                   for v in vars(SVC).values())


def test_private_keys_are_not_ui2_prefixed_and_leave_nothing_behind_after_logout():
    b = Browser()
    t = transport()
    login(b, t).on_logout()
    assert all(not k.startswith("ui2_") for k in SVC.PRIVATE_KEYS)
    assert P.SESSION_KEY_TOKENS not in b.session and SVC._KEY_READ not in b.session


# ════════════════════════════════════════════════════════════════════
# 殼層注入物不變量（L0 HoldingsPanel）
# ════════════════════════════════════════════════════════════════════
def _read(state: S, reason=None, **kw) -> H.HoldingsReadView:
    return H.HoldingsReadView(H.HoldingsAuthView(state, reason), **kw)


@pytest.mark.parametrize("kwargs", [{"login_url": "https://accounts.google.com/x"}, {"on_reload": lambda: None},
                                    {"on_logout": lambda: None}])
def test_panel_unconfigured_cannot_carry_login_or_actions(kwargs):
    with pytest.raises(ValueError):
        HoldingsPanel(_read(S.UNCONFIGURED), **kwargs)


def test_panel_authorized_cannot_carry_login_link_and_login_url_must_be_https():
    with pytest.raises(ValueError):
        HoldingsPanel(_read(S.AUTHORIZED), login_url="https://accounts.google.com/x")
    with pytest.raises(ValueError):
        HoldingsPanel(_read(S.LOGGED_OUT), login_url="http://accounts.google.com/x")
    with pytest.raises(TypeError):
        HoldingsPanel("not a view")                                                  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        HoldingsPanel(_read(S.LOGGED_OUT), on_reload="not callable")                 # type: ignore[arg-type]


def test_panel_has_no_secret_like_field():
    assert [f.name for f in dataclasses.fields(HoldingsPanel)] == ["read", "login_url", "on_reload", "on_logout"]


# ════════════════════════════════════════════════════════════════════
# 守衛 7（行為面，L3）：log／stdout／stderr 不含秘密
# ════════════════════════════════════════════════════════════════════
def test_service_flows_leak_no_secret_to_logs_stdout_stderr(caplog, capsys):
    caplog.set_level(logging.DEBUG)
    scenarios = [lambda: login(Browser(), transport())]
    for name, body, _reason in OWNER_NEGATIVES:
        scenarios.append(lambda body=body: login(Browser(), transport(token=body)))
    for status in (401, 403, 404, 429, 500):
        scenarios.append(lambda status=status: login(Browser(), transport(sheet_status=status)))

    def logout_flow():
        b = Browser()
        login(b, transport()).on_logout()

    scenarios.append(logout_flow)
    for run in scenarios:
        run()
    out = capsys.readouterr()
    text = "\n".join([out.out, out.err, caplog.text] + [r.getMessage() for r in caplog.records])
    for needle in (SYNTH_ACCESS_TOKEN, SYNTH_CODE, SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID,
                   "SYNTHETIC_REFRESH_TOKEN", "intruder@example.invalid", make_id_token(), "synthetic-browser-"):
        assert needle not in text, needle
