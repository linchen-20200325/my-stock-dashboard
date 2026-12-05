"""P3 個人持股唯讀接入 —— L1 客戶端行為測試（假 transport；零網路）。

所有 token／email／Sheet 都是 `tests/fixtures/sheet_readonly_fake_transport.py` 的合成值。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import json
import logging
import urllib.parse

import pytest

from shared import sheet_readonly_oauth_policy as P
from src.data.portfolio import oauth_nonce_store
from src.data.portfolio import sheet_readonly_client as C
from tests.fixtures.sheet_readonly_fake_transport import (
    HEADER_ROW, SECRETS_SECTION_OK, SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_ID, SYNTH_CLIENT_SECRET, SYNTH_CODE,
    SYNTH_NOW, SYNTH_OWNER_EMAIL, SYNTH_REDIRECT_URI, SYNTH_SHEET_ID, FakeTransport, make_config, make_id_token,
    ok, token_body,
)

BIND_A = "a" * 64
BIND_B = "b" * 64
SECRET_NEEDLES = (SYNTH_ACCESS_TOKEN, SYNTH_CODE, SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID,
                  "SYNTHETIC_REFRESH_TOKEN")
VALUES_URL = (f"https://sheets.googleapis.com/v4/spreadsheets/{SYNTH_SHEET_ID}/values/portfolios%21A%3AE")


def now() -> float:
    return SYNTH_NOW


def login_state(binding: str = BIND_A) -> str:
    return C.issue_login_state(binding)


def token_transport(body=None, status: int = 200) -> FakeTransport:
    t = FakeTransport()
    resp = ok(body if body is not None else token_body()) if status == 200 else C.HttpResponse(status, json.dumps(body or {}))
    t.route("POST", P.URL_TOKEN, resp)
    t.route("POST", P.URL_REVOKE, C.HttpResponse(200, "{}"))
    return t


def authorize(t: FakeTransport, *, state: "str | None" = None, binding: str = BIND_A, cfg=None, code=SYNTH_CODE):
    return C.complete_authorization(cfg or make_config(), code=code, state=state or login_state(binding),
                                    binding_hash=binding, transport=t, now=now)


def reason_of(excinfo) -> str:
    return excinfo.value.reason


def tokens(expires_at: float = SYNTH_NOW + 3000) -> C.HoldingsReadonlyTokens:
    return C.HoldingsReadonlyTokens(access_token=SYNTH_ACCESS_TOKEN, expires_at=expires_at)


def sheet_transport(values, status: int = 200) -> FakeTransport:
    t = FakeTransport()
    t.route("GET", P.URL_SHEETS_VALUES_PREFIX, ok({"range": "portfolios!A1:E1000", "majorDimension": "ROWS",
                                                  "values": values}) if status == 200
            else C.HttpResponse(status, "{}"))
    return t


# ════════════════════════════════════════════════════════════════════
# 設定
# ════════════════════════════════════════════════════════════════════
def test_parse_config_ok_and_secrets_not_in_repr():
    cfg, reason = C.parse_config(SECRETS_SECTION_OK)
    assert reason is None and cfg == make_config()
    for needle in (SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID, SYNTH_CLIENT_ID):
        assert needle not in repr(cfg)


@pytest.mark.parametrize("section,expected", [
    (None, P.REASON_NOT_CONFIGURED), ({}, P.REASON_NOT_CONFIGURED), ("x", P.REASON_NOT_CONFIGURED),
    ({**SECRETS_SECTION_OK, "enabled": False}, P.REASON_DISABLED),
    ({**SECRETS_SECTION_OK, "enabled": "false"}, P.REASON_DISABLED),
    ({k: v for k, v in SECRETS_SECTION_OK.items() if k != "enabled"}, P.REASON_DISABLED),
    ({**SECRETS_SECTION_OK, "client_id": ""}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "client_secret": "  "}, P.REASON_CONFIG_INVALID),
    ({k: v for k, v in SECRETS_SECTION_OK.items() if k != "sheet_id"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "sheet_id": "../../etc/passwd"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "sheet_id": "short"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "redirect_uri": "http://evil.invalid/"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "redirect_uri": "https://a.invalid/#frag"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "owner_email": "not-an-email"}, P.REASON_CONFIG_INVALID),
    ({**SECRETS_SECTION_OK, "owner_email": "a@b@c"}, P.REASON_CONFIG_INVALID),
])
def test_parse_config_never_guesses(section, expected):
    cfg, reason = C.parse_config(section)
    assert cfg is None and reason == expected


@pytest.mark.parametrize("value", [True, "true", "TRUE", "1", "yes", "on"])
def test_enabled_accepts_only_explicit_on(value):
    assert C.parse_config({**SECRETS_SECTION_OK, "enabled": value})[0] is not None


@pytest.mark.parametrize("value", [False, "", "no", "off", "0", 1, None, "enabled"])
def test_enabled_everything_else_is_off(value):
    assert C.parse_config({**SECRETS_SECTION_OK, "enabled": value})[0] is None


def test_localhost_http_redirect_allowed_for_dev_only():
    assert C.parse_config({**SECRETS_SECTION_OK, "redirect_uri": "http://localhost:8501/"})[0] is not None
    assert C.parse_config({**SECRETS_SECTION_OK, "redirect_uri": "http://localhost.evil.invalid/"})[0] is None


# ════════════════════════════════════════════════════════════════════
# 守衛 2：授權網址
# ════════════════════════════════════════════════════════════════════
def _auth_params(url: str) -> dict:
    parts = urllib.parse.urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == P.URL_AUTHORIZE
    q = urllib.parse.parse_qs(parts.query, keep_blank_values=True)
    assert all(len(v) == 1 for v in q.values()), "參數不得重複"
    return {k: v[0] for k, v in q.items()}


def test_authorize_url_fixed_parameters():
    state = login_state()
    url = C.build_authorize_url(make_config(), state)
    q = _auth_params(url)
    assert q["access_type"] == "online" and q["include_granted_scopes"] == "false"
    assert q["response_type"] == "code" and q["state"] == state and q["client_id"] == SYNTH_CLIENT_ID
    assert q["redirect_uri"] == SYNTH_REDIRECT_URI
    assert q["scope"].split() == ["https://www.googleapis.com/auth/spreadsheets.readonly", "openid", "email"]
    assert set(q) == {"client_id", "redirect_uri", "response_type", "scope", "access_type",
                      "include_granted_scopes", "state"}                    # 沒有 prompt／login_hint／其他


def test_authorize_url_never_uses_prompt_none_offline_or_write_scopes_or_secrets():
    url = C.build_authorize_url(make_config(), login_state())
    decoded = urllib.parse.unquote_plus(url)
    for bad in ("prompt=", "offline", "include_granted_scopes=true", "login_hint", "auth/drive",
                "auth/spreadsheets ", "auth/spreadsheets&", SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID, SYNTH_CLIENT_SECRET,
                "owner@", "SYNTHETIC_SHEET"):
        assert bad not in decoded, bad
    assert not decoded.rstrip().endswith("auth/spreadsheets")


def test_authorize_url_rejects_foreign_state():
    for bad in ("", "no-prefix", None, 5):
        with pytest.raises(C.SheetReadonlyError) as e:
            C.build_authorize_url(make_config(), bad)  # type: ignore[arg-type]
        assert reason_of(e) == P.REASON_CSRF_REJECTED


def test_issue_state_requires_browser_binding_and_extends_existing():
    with pytest.raises(C.SheetReadonlyError) as e:
        C.issue_login_state(None)
    assert reason_of(e) == P.REASON_NO_BROWSER_BINDING
    s1 = C.issue_login_state(BIND_A)
    assert s1.startswith(P.STATE_PREFIX)
    assert C.issue_login_state(BIND_A, existing=s1) == s1                   # 同 session 延長、不換
    assert C.issue_login_state(BIND_A, existing="legacy-nonce") != "legacy-nonce"   # 非本流程字串 → 新發


# ════════════════════════════════════════════════════════════════════
# 回呼參數
# ════════════════════════════════════════════════════════════════════
def test_interpret_callback_reads_only_code_state_error_and_sanitises_error():
    q = {"code": "C1", "state": "S1", "scope": "x", "authuser": "0", "sheet": "EVIL", "ui2_dev": "1"}
    assert C.interpret_callback(q) == ("C1", "S1", None)
    assert C.interpret_callback({"error": "access_denied", "state": "S"}) == (None, "S", "access_denied")
    assert C.interpret_callback({"error": "<script>"})[2] == "(無法解析)"
    assert C.interpret_callback({"code": ["a", "b"], "state": 5}) == (None, None, None)
    assert C.interpret_callback({}) == (None, None, None) and C.interpret_callback(None) == (None, None, None)  # type: ignore[arg-type]


# ════════════════════════════════════════════════════════════════════
# 守衛 3：換 token ＋ 驗證
# ════════════════════════════════════════════════════════════════════
def test_authorization_happy_path_makes_exactly_one_post_and_stores_only_short_lived_token():
    t = token_transport()
    result = authorize(t)
    assert result.access_token == SYNTH_ACCESS_TOKEN and result.expires_at == SYNTH_NOW + 3599
    assert [(c.method, c.url) for c in t.calls] == [("POST", P.URL_TOKEN)]
    form = t.calls[0].form
    assert form == {"code": SYNTH_CODE, "client_id": SYNTH_CLIENT_ID, "client_secret": SYNTH_CLIENT_SECRET,
                    "redirect_uri": SYNTH_REDIRECT_URI, "grant_type": "authorization_code"}
    assert SYNTH_ACCESS_TOKEN not in repr(result) and SYNTH_ACCESS_TOKEN not in str(result)
    assert not hasattr(result, "refresh_token")


@pytest.mark.parametrize("scope", [
    "https://www.googleapis.com/auth/spreadsheets.readonly openid https://www.googleapis.com/auth/userinfo.email",
    "openid email https://www.googleapis.com/auth/spreadsheets.readonly",
    "https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/spreadsheets.readonly   openid",
])
def test_scope_accepts_google_normalised_forms_of_exactly_three(scope):
    assert authorize(token_transport(token_body(scope=scope))).access_token == SYNTH_ACCESS_TOKEN


@pytest.mark.parametrize("scope", [
    # 多帶寫入／Drive／其他 scope
    "https://www.googleapis.com/auth/spreadsheets.readonly openid email https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/spreadsheets.readonly openid email https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets.readonly openid email https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/spreadsheets.readonly openid email profile",
    # 把 readonly 換成寫入
    "https://www.googleapis.com/auth/spreadsheets openid email",
    # 少一個
    "https://www.googleapis.com/auth/spreadsheets.readonly openid",
    "openid email",
    "", None, 5,
])
def test_wrong_scope_set_is_rejected_and_token_revoked(scope):
    body = token_body()
    body["scope"] = scope
    t = token_transport(body)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_SCOPE_MISMATCH
    revokes = [c for c in t.calls if c.url == P.URL_REVOKE]
    assert len(revokes) == 1 and revokes[0].form == {"token": SYNTH_ACCESS_TOKEN}
    assert all(c.method == "POST" for c in t.calls)                      # 沒有任何讀取


def test_refresh_token_in_response_is_rejected_and_both_tokens_revoked():
    t = token_transport(token_body(refresh_token="SYNTHETIC_REFRESH_TOKEN"))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_UNEXPECTED_GRANT
    assert sorted(c.form["token"] for c in t.calls if c.url == P.URL_REVOKE) == sorted(
        [SYNTH_ACCESS_TOKEN, "SYNTHETIC_REFRESH_TOKEN"])


@pytest.mark.parametrize("claims,expected", [
    ({"aud": "someone-elses-client"}, P.REASON_ID_TOKEN_INVALID),
    ({"aud": None}, P.REASON_ID_TOKEN_INVALID),
    ({"aud": [SYNTH_CLIENT_ID, "other"]}, P.REASON_ID_TOKEN_INVALID),            # 多 aud 但無 azp
    ({"iss": "https://evil.invalid"}, P.REASON_ID_TOKEN_INVALID),
    ({"iss": None}, P.REASON_ID_TOKEN_INVALID),
    ({"email_verified": False}, P.REASON_ID_TOKEN_INVALID),
    ({"email_verified": "false"}, P.REASON_ID_TOKEN_INVALID),
    ({"email_verified": None}, P.REASON_ID_TOKEN_INVALID),
    ({"exp": int(SYNTH_NOW) - 1}, P.REASON_ID_TOKEN_INVALID),
    ({"exp": int(SYNTH_NOW)}, P.REASON_ID_TOKEN_INVALID),
    ({"exp": None}, P.REASON_ID_TOKEN_INVALID),
    ({"exp": "9999999999"}, P.REASON_ID_TOKEN_INVALID),
    ({"email": "someone.else@example.invalid"}, P.REASON_NOT_OWNER),
    ({"email": None}, P.REASON_NOT_OWNER),
    ({"email": "owner@example.invalid.attacker.invalid"}, P.REASON_NOT_OWNER),
])
def test_id_token_negative_cases_reject_and_revoke(claims, expected):
    t = token_transport(token_body(id_token=make_id_token(**claims)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == expected
    assert [c.form for c in t.calls if c.url == P.URL_REVOKE] == [{"token": SYNTH_ACCESS_TOKEN}]


@pytest.mark.parametrize("id_token", [None, "", "not-a-jwt", "a.b.c", "a.e30.", 5])
def test_missing_or_malformed_id_token_rejected(id_token):
    body = token_body()
    if id_token is None:
        body.pop("id_token")
    else:
        body["id_token"] = id_token
    t = token_transport(body)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_ID_TOKEN_INVALID
    assert len([c for c in t.calls if c.url == P.URL_REVOKE]) == 1


def test_owner_email_match_is_case_insensitive_and_azp_audience_list_ok():
    assert authorize(token_transport(token_body(id_token=make_id_token(email=SYNTH_OWNER_EMAIL.upper())))).access_token
    ok_list = make_id_token(aud=[SYNTH_CLIENT_ID, "other"], azp=SYNTH_CLIENT_ID)
    assert authorize(token_transport(token_body(id_token=ok_list))).access_token
    assert authorize(token_transport(token_body(id_token=make_id_token(email_verified="true")))).access_token
    assert authorize(token_transport(token_body(id_token=make_id_token(iss="accounts.google.com")))).access_token


@pytest.mark.parametrize("patch", [
    {"access_token": None}, {"access_token": ""}, {"token_type": "mac"}, {"token_type": None},
    {"expires_in": None}, {"expires_in": 0}, {"expires_in": -5}, {"expires_in": "3600"}, {"expires_in": True},
])
def test_malformed_token_response_rejected(patch):
    body = token_body(**patch)
    t = token_transport(body)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_TOKEN_RESPONSE_INVALID


def test_non_json_or_non_object_token_response_rejected():
    for text in ("<html>", "[]", "null", ""):
        t = FakeTransport().route("POST", P.URL_TOKEN, C.HttpResponse(200, text))
        with pytest.raises(C.SheetReadonlyError) as e:
            authorize(t)
        assert reason_of(e) == P.REASON_TOKEN_RESPONSE_INVALID


@pytest.mark.parametrize("status", [400, 401, 403, 429, 500])
def test_token_exchange_http_failure_has_one_reason_and_no_retry(status):
    t = token_transport({"error": "invalid_grant", "error_description": SYNTH_CODE}, status=status)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_TOKEN_EXCHANGE_FAILED and SYNTH_CODE not in str(e.value)
    assert len(t.calls) == 1


def test_revoke_failure_does_not_mask_the_original_reason():
    body = token_body(scope="https://www.googleapis.com/auth/spreadsheets openid email")
    t = FakeTransport().route("POST", P.URL_TOKEN, ok(body)).route("POST", P.URL_REVOKE, [RuntimeError(SYNTH_ACCESS_TOKEN)])
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_SCOPE_MISMATCH


def test_revoke_token_is_best_effort_and_never_raises():
    t = FakeTransport().route("POST", P.URL_REVOKE, [C.HttpResponse(200, "{}"), C.HttpResponse(400, "{}"), OSError("x")])
    assert C.revoke_token(SYNTH_ACCESS_TOKEN, t) is True
    assert C.revoke_token(SYNTH_ACCESS_TOKEN, t) is False
    assert C.revoke_token(SYNTH_ACCESS_TOKEN, t) is False
    assert C.revoke_token("", t) is False and len(t.calls) == 3


def test_transport_exception_becomes_network_reason_without_message():
    t = FakeTransport().route("POST", P.URL_TOKEN, [ConnectionError(f"boom {SYNTH_CLIENT_SECRET} {SYNTH_CODE}")])
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_NETWORK and SYNTH_CLIENT_SECRET not in str(e.value) and e.value.__cause__ is None


# ════════════════════════════════════════════════════════════════════
# CSRF（nonce 一次性、綁瀏覽器、有 TTL、只認本流程前綴）——每一個負例都**零網路**
# ════════════════════════════════════════════════════════════════════
def test_callback_state_unknown_reused_mismatched_missing_cookie_and_foreign_prefix():
    t = token_transport()
    # 沒登記過
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t, state=P.STATE_PREFIX + "never-issued")
    assert reason_of(e) == P.REASON_CSRF_REJECTED
    # 一次性：成功後同一 state 再用 → 拒絕
    s = login_state()
    authorize(t, state=s)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t, state=s)
    assert reason_of(e) == P.REASON_CSRF_REJECTED
    # 另一個瀏覽器（攻擊者把自己的 code+state 塞給受害者）
    s2 = login_state(BIND_A)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t, state=s2, binding=BIND_B)
    assert reason_of(e) == P.REASON_CSRF_REJECTED
    # 比對失敗也燒掉：原瀏覽器之後也不能再用
    with pytest.raises(C.SheetReadonlyError):
        authorize(t, state=s2, binding=BIND_A)
    # 讀不到 cookie
    s3 = login_state(BIND_A)
    with pytest.raises(C.SheetReadonlyError) as e:
        C.complete_authorization(make_config(), code=SYNTH_CODE, state=s3, binding_hash=None, transport=t, now=now)
    assert reason_of(e) == P.REASON_CSRF_REJECTED
    assert len(t.calls) == 1                                           # 只有前面那一次成功的換 token


def test_callback_foreign_prefix_does_not_burn_a_legacy_nonce():
    legacy = "legacy-style-nonce-0001"
    assert oauth_nonce_store.issue(legacy, BIND_A)
    t = token_transport()
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t, state=legacy)
    assert reason_of(e) == P.REASON_CSRF_REJECTED and t.calls == []
    assert oauth_nonce_store.consume(legacy, BIND_A) == (True, oauth_nonce_store.REASON_OK)


def test_callback_state_expires(monkeypatch):
    t = token_transport()
    clock = {"v": 1000.0}
    monkeypatch.setattr(oauth_nonce_store, "_now", lambda: clock["v"])
    s = login_state()
    clock["v"] += 10 ** 6
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t, state=s)
    assert reason_of(e) == P.REASON_CSRF_REJECTED and t.calls == []


@pytest.mark.parametrize("code,state", [(None, "S"), ("", "S"), ("C", None), ("C", 5), ("x" * 5000, "S")])
def test_callback_bad_params_are_rejected_before_any_network(code, state):
    t = token_transport()
    with pytest.raises(C.SheetReadonlyError) as e:
        C.complete_authorization(make_config(), code=code, state=state, binding_hash=BIND_A, transport=t, now=now)
    assert reason_of(e) == P.REASON_CALLBACK_BAD_PARAMS and t.calls == []


def test_not_owner_is_rejected_after_exchange_and_revoked():
    t = token_transport(token_body(id_token=make_id_token(email="intruder@example.invalid")))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_NOT_OWNER
    assert "GET" not in {c.method for c in t.calls}                    # 非擁有者連 Sheet 都不會被碰


# ════════════════════════════════════════════════════════════════════
# 守衛 4：只 GET 鎖定的 Sheet、只 POST token／revoke（含主機白名單）
# ════════════════════════════════════════════════════════════════════
def test_read_makes_exactly_one_get_to_the_locked_sheet_url_with_bearer_header():
    t = sheet_transport([HEADER_ROW, ["核心", "2330", "2", "600", "2026-01-01"]])
    res = C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert [(c.method, c.url) for c in t.calls] == [("GET", VALUES_URL)]
    assert t.calls[0].headers == {"Authorization": f"Bearer {SYNTH_ACCESS_TOKEN}"} and t.calls[0].form == {}
    assert "?" not in t.calls[0].url and SYNTH_ACCESS_TOKEN not in t.calls[0].url
    assert res.records == ({"ticker": "2330", "lots": 2.0, "avg_price": 600.0},) and res.header_state == "ok"


def test_full_flow_uses_only_post_token_post_revoke_get_values():
    t = token_transport()
    t.route("GET", P.URL_SHEETS_VALUES_PREFIX, ok({"values": [HEADER_ROW]}))
    tk = authorize(t)
    C.read_portfolio_sheet(tk, make_config(), t, now=now)
    C.revoke_token(tk.access_token, t)
    assert [(c.method, c.url) for c in t.calls] == [
        ("POST", P.URL_TOKEN), ("GET", VALUES_URL), ("POST", P.URL_REVOKE)]


@pytest.mark.parametrize("method,url", [
    ("GET", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE?x=1"),
    ("GET", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/OTHER%21A%3AE"),
    ("GET", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE:append"),
    ("GET", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID),
    ("GET", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values:batchGet"),
    ("PUT", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("POST", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("POST", "https://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + ":batchUpdate"),
    ("DELETE", P.URL_REVOKE), ("GET", P.URL_TOKEN), ("GET", P.URL_REVOKE),
    ("POST", "https://www.googleapis.com/drive/v3/files"),
    ("GET", "http://sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("GET", "https://sheets.googleapis.com:8443/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("GET", "https://user@sheets.googleapis.com/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("GET", "https://sheets.googleapis.com.evil.invalid/v4/spreadsheets/" + SYNTH_SHEET_ID + "/values/portfolios%21A%3AE"),
    ("POST", "https://oauth2.googleapis.com/token/../revoke"),
    ("POST", "https://oauth2.googleapis.com/tokeninfo"),
    ("GET", "https://evil.invalid/"), ("GET", "not a url"),
])
def test_send_refuses_every_request_outside_the_three_allowed_shapes_without_sending(method, url):
    t = FakeTransport()
    with pytest.raises(C.SheetReadonlyError) as e:
        C._send(t, method, url)
    assert reason_of(e) == P.REASON_HOST_NOT_ALLOWED and t.calls == []


@pytest.mark.parametrize("sid", ["", "short", "../x", "a b" * 5, "x" * 200, None])
def test_read_refuses_an_invalid_sheet_id_before_building_a_url(sid):
    t = sheet_transport([HEADER_ROW])
    with pytest.raises(C.SheetReadonlyError):
        C.read_portfolio_sheet(tokens(), make_config(sheet_id=sid), t, now=now)
    assert t.calls == []


def test_default_requests_transport_never_follows_redirects(monkeypatch):
    seen = {}

    class R:
        status_code = 200
        text = "{}"

    def fake_request(method, url, **kw):
        seen.update(method=method, url=url, **kw)
        return R()

    import requests
    monkeypatch.setattr(requests, "request", fake_request)
    resp = C.RequestsTransport().send("GET", VALUES_URL, headers={"Authorization": "Bearer x"})
    assert resp == C.HttpResponse(200, "{}") and seen["allow_redirects"] is False and seen["timeout"] == P.HTTP_TIMEOUT_SEC


# ════════════════════════════════════════════════════════════════════
# 讀取與解析
# ════════════════════════════════════════════════════════════════════
def test_parse_rows_blank_cells_are_none_not_zero_and_thousand_separators_work():
    values = [HEADER_ROW,
              ["核心", "0050", "2", "1,050.5", ""],
              ["核心", "2330", "", "600", ""],          # 張數空白 → None
              ["核心", "2317", "3", "", ""],            # 均價空白 → None
              ["衛星", "00878", 5, 21.5],               # 短列（Sheets 會裁掉尾端空白）、數字型
              ["", "", "", "", ""], [],                 # 全空白列：不算
              ]
    res = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport(values), now=now)
    assert res.records == (
        {"ticker": "0050", "lots": 2.0, "avg_price": 1050.5},
        {"ticker": "2330", "lots": None, "avg_price": 600.0},
        {"ticker": "2317", "lots": 3.0, "avg_price": None},
        {"ticker": "00878", "lots": 5.0, "avg_price": 21.5},
    )
    assert (res.rows_seen, res.rows_dropped) == (4, 0) and res.portfolio_names == ("核心", "衛星")
    assert all(isinstance(r["ticker"], str) for r in res.records)       # 0050 不變 50


def test_dropped_rows_are_counted_not_silent():
    values = [HEADER_ROW,
              ["核心", "2330", "1", "600", ""],
              ["核心", "", "1", "600", ""],             # ticker 空
              ["核心", "BAD1", "0", "10", ""],          # 0
              ["核心", "BAD2", "-1", "10", ""],         # 負
              ["核心", "BAD3", "x", "10", ""],          # 非數字
              ["核心", "BAD4", "nan", "10", ""],        # 非有限
              ["核心", "BAD5", "inf", "10", ""],
              ["核心", "BAD6", "1", "1e999", ""]]       # 溢位
    res = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport(values), now=now)
    assert [r["ticker"] for r in res.records] == ["2330"]
    assert (res.rows_seen, res.rows_dropped) == (8, 7)


@pytest.mark.parametrize("header", [
    ["name", "ticker", "lots", "avg_price"],                         # 缺一欄
    ["ticker", "name", "lots", "avg_price", "updated_at"],           # 順序
    ["Name", "ticker", "lots", "avg_price", "updated_at"],           # 大小寫
    ["name", "ticker", "lots", "avg_price", "updated"],
    ["", "ticker", "lots", "avg_price", "updated_at"],
    [],                                                              # 第一列空、下面卻有資料
])
def test_header_must_equal_existing_headers_exactly(header):
    t = sheet_transport([header, ["核心", "2330", "1", "600", ""]])
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert reason_of(e) == P.REASON_HEADER_MISMATCH


def test_header_constant_is_the_existing_one():
    from src.data.portfolio.gsheet_portfolio import _HEADERS
    assert list(_HEADERS) == HEADER_ROW


def test_empty_sheet_and_header_only_are_zero_rows_not_errors():
    for values in ([], None, [[]], [["", " "]]):
        body = {"values": values} if values is not None else {}
        t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, ok(body))
        res = C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
        assert (res.records, res.rows_seen, res.rows_dropped, res.header_state) == ((), 0, 0, "empty")
    res = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport([HEADER_ROW]), now=now)
    assert (res.records, res.rows_seen, res.header_state) == ((), 0, "ok")


@pytest.mark.parametrize("text", ["<html>", "[]", "null", "", '{"values": "x"}', '{"values": [1, 2]}'])
def test_malformed_sheet_response_is_rejected(text):
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, C.HttpResponse(200, text))
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert reason_of(e) == P.REASON_RESPONSE_INVALID


def test_too_many_rows_fails_loud_instead_of_truncating():
    t = sheet_transport([HEADER_ROW] + [["n", "2330", "1", "1", ""]] * P.SHEET_MAX_ROWS)
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert reason_of(e) == P.REASON_TOO_MANY_ROWS


# ════════════════════════════════════════════════════════════════════
# 守衛 12（L1 部分）：到期與 401／403／404／429／5xx
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("delta,expired", [(-1, True), (0, True), (59, True), (60, True), (61, False), (3000, False)])
def test_expiry_check_reserves_sixty_seconds_and_sends_nothing_when_expired(delta, expired):
    t = sheet_transport([HEADER_ROW])
    tk = tokens(expires_at=SYNTH_NOW + delta)
    if expired:
        with pytest.raises(C.SheetReadonlyError) as e:
            C.read_portfolio_sheet(tk, make_config(), t, now=now)
        assert reason_of(e) == P.REASON_TOKEN_EXPIRED and t.calls == []
    else:
        C.read_portfolio_sheet(tk, make_config(), t, now=now)
        assert len(t.calls) == 1


@pytest.mark.parametrize("status,reason", [
    (401, P.REASON_HTTP_401), (403, P.REASON_HTTP_403), (404, P.REASON_HTTP_404), (429, P.REASON_HTTP_429),
    (500, P.REASON_HTTP_5XX), (503, P.REASON_HTTP_5XX), (599, P.REASON_HTTP_5XX),
    (400, P.REASON_HTTP_OTHER), (302, P.REASON_HTTP_OTHER), (418, P.REASON_HTTP_OTHER),
])
def test_http_failures_map_to_reason_codes_and_never_retry(status, reason):
    t = sheet_transport([HEADER_ROW], status=status)
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert reason_of(e) == reason and len(t.calls) == 1


def test_expired_and_401_reasons_are_the_relogin_class():
    assert P.REASONS_EXPIRED == {P.REASON_TOKEN_EXPIRED, P.REASON_HTTP_401}


def test_read_transport_exception_is_network_reason():
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, [TimeoutError(SYNTH_ACCESS_TOKEN)])
    with pytest.raises(C.SheetReadonlyError) as e:
        C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert reason_of(e) == P.REASON_NETWORK and SYNTH_ACCESS_TOKEN not in str(e.value)


def test_unscripted_request_in_fake_transport_is_a_test_failure_not_silence():
    with pytest.raises(AssertionError):
        FakeTransport().send("GET", VALUES_URL)


# ════════════════════════════════════════════════════════════════════
# 守衛 9（L1 部分）：兩個假 session 互不影響
# ════════════════════════════════════════════════════════════════════
def test_two_sessions_are_isolated():
    s_a, s_b = login_state(BIND_A), login_state(BIND_B)
    assert s_a != s_b
    t = token_transport()
    with pytest.raises(C.SheetReadonlyError):
        authorize(t, state=s_a, binding=BIND_B)                        # B 拿不到 A 的 state
    tk_b = authorize(t, state=s_b, binding=BIND_B)                      # B 自己的仍可用（A 的失敗沒連坐）
    assert tk_b.access_token == SYNTH_ACCESS_TOKEN
    tk_a = authorize(token_transport(token_body(access_token="SYNTHETIC_ACCESS_TOKEN_FOR_A_xxxx")),
                     state=login_state(BIND_A), binding=BIND_A)
    assert tk_a.access_token != tk_b.access_token and tk_a is not tk_b


def test_module_keeps_no_global_state_after_flows():
    def snapshot():
        return {k: json.dumps(v, default=repr, sort_keys=True) for k, v in vars(C).items()
                if isinstance(v, (dict, list, set))}

    before = snapshot()
    t = token_transport()
    t.route("GET", P.URL_SHEETS_VALUES_PREFIX, ok({"values": [HEADER_ROW]}))
    tk = authorize(t)
    C.read_portfolio_sheet(tk, make_config(), t, now=now)
    C.revoke_token(tk.access_token, t)
    assert snapshot() == before
    assert not any(isinstance(v, (C.HoldingsReadonlyTokens, C.HoldingsReadonlyConfig)) for v in vars(C).values())


# ════════════════════════════════════════════════════════════════════
# 守衛 7（行為面）：log／stdout／stderr 絕不含秘密
# ════════════════════════════════════════════════════════════════════
def _blob(caplog, capsys) -> str:
    out = capsys.readouterr()
    return "\n".join([out.out, out.err, caplog.text] + [r.getMessage() for r in caplog.records])


def test_no_secret_in_logs_stdout_stderr_across_success_and_failure_flows(caplog, capsys):
    caplog.set_level(logging.DEBUG)
    big_scope = "https://www.googleapis.com/auth/spreadsheets openid email"
    scenarios = [
        lambda: authorize(token_transport()),
        lambda: authorize(token_transport(token_body(scope=big_scope))),
        lambda: authorize(token_transport(token_body(refresh_token="SYNTHETIC_REFRESH_TOKEN"))),
        lambda: authorize(token_transport(token_body(id_token=make_id_token(email="intruder@example.invalid")))),
        lambda: authorize(token_transport({"error": "invalid_grant", "error_description": SYNTH_CODE}, status=400)),
        lambda: authorize(FakeTransport().route("POST", P.URL_TOKEN, [ConnectionError(SYNTH_CLIENT_SECRET)])),
        lambda: authorize(token_transport(), state=P.STATE_PREFIX + "unknown"),
        lambda: C.read_portfolio_sheet(tokens(), make_config(), sheet_transport([HEADER_ROW], status=403), now=now),
        lambda: C.read_portfolio_sheet(tokens(SYNTH_NOW), make_config(), sheet_transport([HEADER_ROW]), now=now),
        lambda: C.read_portfolio_sheet(tokens(), make_config(), sheet_transport([["x"]]), now=now),
        lambda: C.read_portfolio_sheet(tokens(), make_config(), sheet_transport([HEADER_ROW, ["n", "2330", "1", "1", ""]]), now=now),
        lambda: C.revoke_token(SYNTH_ACCESS_TOKEN, FakeTransport().route("POST", P.URL_REVOKE, [OSError(SYNTH_ACCESS_TOKEN)])),
        lambda: C.build_authorize_url(make_config(), login_state()),
    ]
    for run in scenarios:
        try:
            run()
        except C.SheetReadonlyError:
            pass
    text = _blob(caplog, capsys)
    assert "holdings_readonly" in text                                   # 守衛不是空轉：確實有記到原因碼
    for needle in SECRET_NEEDLES + (BIND_A, BIND_B, make_id_token(), "refresh"):
        assert needle not in text, needle


def test_log_lines_contain_only_reason_codes_and_known_tokens(caplog):
    import re
    caplog.set_level(logging.DEBUG)
    with pytest.raises(C.SheetReadonlyError):
        authorize(token_transport(token_body(scope="openid")))
    with pytest.raises(C.SheetReadonlyError):
        authorize(token_transport(), state=P.STATE_PREFIX + "unknown")
    assert caplog.records
    for rec in caplog.records:
        assert rec.name == "sheet_readonly_client"
        assert re.fullmatch(r"holdings_readonly( [a-z_]+=[A-Za-z0-9_.()-]+)+", rec.getMessage()), rec.getMessage()


def test_error_objects_and_reprs_never_embed_secrets():
    for obj in (tokens(), make_config(), C.HttpResponse(200, SYNTH_ACCESS_TOKEN), C.SheetReadonlyError(P.REASON_NETWORK)):
        assert not any(n in repr(obj) + str(obj) for n in SECRET_NEEDLES)
