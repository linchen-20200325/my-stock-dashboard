"""P3 個人持股唯讀接入 —— 非作者 QA（PR #1315）判 FAIL 後的修復測試（假 transport；零網路）。

涵蓋：
- M1：不可信回應裡「大到轉不成 float 的整數」（400 位）不得造成未捕捉的 `OverflowError`（Sheet 儲存格／`expires_in`／id_token `exp`）；
  L3 入口對任何非預期例外 fail closed（錯誤面板、丟 token＋盡力撤銷、不上拋、log 只記原因碼）。
- 回呼先驗再丟：偽造的回呼連結不得登出已授權的 session；合法回呼仍可換新 token。
- B1：L0 結局詞彙改名後與資料層／adapter 的逐值對映（對映表在 `test_p3_holdings_outcome_vs_adapter.py`）。

全部用 `tests/fixtures/sheet_readonly_fake_transport.py` 的合成值。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import json
import logging

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from shared.ui2_contract import holdings_read_outcome as OUT
from src.data.portfolio import sheet_readonly_client as C
from src.services import ui2_holdings_readonly_service as SVC
from tests.fixtures.sheet_readonly_fake_transport import (
    HEADER_ROW, SYNTH_ACCESS_TOKEN, SYNTH_CODE, SYNTH_NOW, FakeTransport, make_config, make_id_token, ok, token_body,
)
from tests.test_p3_holdings_client import BIND_A, authorize, reason_of, sheet_transport, token_transport, tokens
from tests.test_p3_holdings_service import SHEET_VALUES, Browser, login, methods, transport

HUGE = 10 ** 400                      # 400 位整數：合法 JSON、Python 的 int 沒有上限，但 `float(HUGE)` 丟 OverflowError


def _now() -> float:
    return SYNTH_NOW


def _revoked(t: FakeTransport) -> list[str]:
    return [c.form["token"] for c in t.calls if c.url == P.URL_REVOKE]


# ════════════════════════════════════════════════════════════════════
# M1 ─ L1：`_number`／Sheet 儲存格
# ════════════════════════════════════════════════════════════════════
def test_number_helper_returns_none_instead_of_raising_for_huge_ints():
    assert C._number(HUGE) is None and C._number(-HUGE) is None
    assert C._number(float("inf")) is None and C._number(float("nan")) is None and C._number(True) is None
    assert C._number("5") is None and C._number(None) is None
    assert C._number(5) == 5.0 and C._number(3599.5) == 3599.5


def test_the_underlying_python_behaviour_is_what_we_think_it_is():
    """前提確認：這兩個呼叫確實會丟 OverflowError（所以守衛不是在防一個不存在的問題）。"""
    with pytest.raises(OverflowError):
        float(HUGE)
    import math
    with pytest.raises(OverflowError):
        math.isfinite(HUGE)


@pytest.mark.parametrize("row", [
    ["p", "2330", HUGE, "1", ""], ["p", "2330", "1", HUGE, ""], ["p", "2330", -HUGE, "1", ""],
    ["p", "2330", 3, HUGE, ""], ["p", "2330", float(10 ** 300), HUGE, ""],
], ids=["lots", "avg_price", "negative", "second_col_ok_first_ok", "mixed"])
def test_huge_integer_cell_in_the_sheet_response_is_response_invalid_not_overflow(row):
    t = sheet_transport([HEADER_ROW, ["a", "1101", "1", "2", ""], row])
    with pytest.raises(C.SheetReadonlyError) as e:                      # 不是 OverflowError
        C.read_portfolio_sheet(tokens(), make_config(), t, now=_now)
    assert reason_of(e) == P.REASON_RESPONSE_INVALID
    assert len(t.calls) == 1                                            # 不重試


def test_a_normal_sheet_next_to_the_huge_one_is_still_read_fine():
    r = C.read_portfolio_sheet(tokens(), make_config(), sheet_transport([HEADER_ROW, ["a", "1101", 1, 2, ""]]), now=_now)
    assert [(x["ticker"], x["lots"], x["avg_price"]) for x in r.records] == [("1101", 1.0, 2.0)]


# ════════════════════════════════════════════════════════════════════
# M1 ─ L1：token 回應
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("expires_in", [HUGE, -HUGE, float("inf")], ids=["huge", "neg_huge", "inf"])
def test_huge_expires_in_is_token_response_invalid_and_the_access_token_is_revoked(expires_in):
    body = token_body()
    body["expires_in"] = expires_in
    t = token_transport(body)
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_TOKEN_RESPONSE_INVALID
    assert _revoked(t) == [SYNTH_ACCESS_TOKEN]                          # 走既有的 revoke 路徑


@pytest.mark.parametrize("exp", [HUGE, -HUGE], ids=["huge", "neg_huge"])
def test_huge_id_token_exp_is_id_token_invalid_and_the_access_token_is_revoked(exp):
    t = token_transport(token_body(id_token=make_id_token(exp=exp)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    assert reason_of(e) == P.REASON_ID_TOKEN_INVALID
    assert _revoked(t) == [SYNTH_ACCESS_TOKEN]


# ════════════════════════════════════════════════════════════════════
# M1 ─ L3：端到端（假 session）
# ════════════════════════════════════════════════════════════════════
def test_l3_huge_cell_is_an_error_panel_with_response_invalid_and_no_exception():
    b = Browser()
    t = transport(values=[HEADER_ROW, ["p", "2330", HUGE, "1", ""]])
    panel = login(b, t)                                                  # 不丟例外
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_RESPONSE_INVALID
    assert panel.read.rows == () and b.query == {}                       # 回呼參數已清
    rec = SVC.read_record(b.session)
    assert rec.outcome == OUT.OUTCOME_OTHER and rec.reason_code == P.REASON_RESPONSE_INVALID
    assert (rec.rows_seen, rec.rows_dropped, rec.portfolio_name_count) == (None, None, None)   # 失敗：計數未知，不是 0


@pytest.mark.parametrize("which", ["expires_in", "exp"])
def test_l3_huge_token_numbers_are_an_error_panel_and_the_token_is_revoked_and_not_kept(which):
    b = Browser()
    body = token_body()
    if which == "expires_in":
        body["expires_in"] = HUGE
        reason = P.REASON_TOKEN_RESPONSE_INVALID
    else:
        body = token_body(id_token=make_id_token(exp=HUGE))
        reason = P.REASON_ID_TOKEN_INVALID
    t = transport(token=body)
    panel = login(b, t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == reason
    assert P.SESSION_KEY_TOKENS not in b.session
    assert _revoked(t) == [SYNTH_ACCESS_TOKEN] and not any(c.method == "GET" for c in t.calls)


# ════════════════════════════════════════════════════════════════════
# M1 ─ L3：非預期例外一律 fail closed
# ════════════════════════════════════════════════════════════════════
class _Boom(RuntimeError):
    pass


def test_unexpected_exception_during_a_read_is_fail_closed_revokes_and_does_not_propagate(monkeypatch, caplog):
    b = Browser()
    t = transport()
    panel = login(b, t)
    assert panel.read.auth.state is S.AUTHORIZED
    n_revoke = len(_revoked(t))

    def explode(*_a, **_k):
        raise _Boom("SECRET-IN-MESSAGE " + SYNTH_ACCESS_TOKEN)

    monkeypatch.setattr(C, "read_portfolio_sheet", explode)
    panel.on_reload()
    with caplog.at_level(logging.DEBUG):
        after = b.run(t)                                                 # 不上拋
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    assert after.read.rows == () and after.on_reload is None and after.on_logout is None
    assert P.SESSION_KEY_TOKENS not in b.session and SVC._KEY_READ not in b.session   # 丟 token
    assert _revoked(t)[n_revoke:] == [SYNTH_ACCESS_TOKEN]                # 盡力撤銷
    text = " ".join(r.getMessage() for r in caplog.records)
    assert P.REASON_UNEXPECTED_ERROR in text and "_Boom" in text         # 只記原因碼＋例外類別名
    assert "SECRET-IN-MESSAGE" not in text and SYNTH_ACCESS_TOKEN not in text
    monkeypatch.undo()
    nxt = b.run(t)                                                       # 下一輪：仍看得到「錯誤」，而且可以重新登入（沒有殘留 token）
    assert nxt.read.auth.state is S.ERROR and nxt.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR and nxt.login_url
    rec = SVC.read_record(b.session)
    assert rec.outcome == OUT.OUTCOME_OTHER and rec.reason_code == P.REASON_UNEXPECTED_ERROR


def test_unexpected_exception_during_the_callback_still_clears_the_query_and_never_propagates(monkeypatch):
    b = Browser()
    t = transport()
    first = b.run(t)
    b.callback(b.state_of(first))

    def explode(*_a, **_k):
        raise ZeroDivisionError("x")

    monkeypatch.setattr(C, "exchange_and_verify", explode)
    panel = b.run(t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    assert b.query == {} and P.SESSION_KEY_TOKENS not in b.session


def test_fail_closed_survives_even_when_the_revoke_itself_blows_up(monkeypatch):
    b = Browser()
    t = transport()
    panel = login(b, t)
    monkeypatch.setattr(C, "read_portfolio_sheet", lambda *a, **k: (_ for _ in ()).throw(_Boom()))
    monkeypatch.setattr(C, "revoke_token", lambda *a, **k: (_ for _ in ()).throw(OSError("net")))
    panel.on_reload()
    after = b.run(t)
    assert after.read.auth.state is S.ERROR and P.SESSION_KEY_TOKENS not in b.session


def test_the_entry_point_keeps_its_name_signature_and_docstring():
    assert SVC.run_holdings_readonly.__name__ == "run_holdings_readonly"
    assert SVC.run_holdings_readonly.__doc__ and "每個 rerun" in SVC.run_holdings_readonly.__doc__


def test_base_exceptions_are_not_swallowed(monkeypatch):
    class Stop(BaseException):
        pass

    b = Browser()
    t = transport()
    panel = login(b, t)

    def stop(*_a, **_k):
        raise Stop()

    monkeypatch.setattr(C, "read_portfolio_sheet", stop)
    panel.on_reload()
    with pytest.raises(Stop):                                            # Streamlit 的 rerun／stop 控制流程不能被吃掉
        b.run(t)


def test_unconfigured_path_is_untouched_by_the_fail_closed_wrapper():
    b = Browser()
    t = FakeTransport()
    panel = b.run(t, section=None)
    assert panel.read.auth.state is S.UNCONFIGURED and t.calls == [] and b.session == {}


# ════════════════════════════════════════════════════════════════════
# 回呼先驗再丟：偽造連結不得登出已授權的 session
# ════════════════════════════════════════════════════════════════════
def _authorized():
    b = Browser()
    t = transport()
    panel = login(b, t)
    assert panel.read.auth.state is S.AUTHORIZED
    return b, t, panel


def _snapshot(b: Browser):
    return {k: b.session[k] for k in b.session}                          # 值是不可變／凍結物件；比身分與相等


@pytest.mark.parametrize("query", [
    {"code": "x", "state": "ro1.forged"},
    {"code": SYNTH_CODE, "state": P.STATE_PREFIX + "never-issued"},
    {"code": "x", "state": "no-prefix"},
    {"state": "ro1.forged"},
    {"code": "x"},
    {"error": "access_denied"},
    {"error": "access_denied", "state": "ro1.forged"},
    {"code": "x", "state": "ro1.forged", "error": "access_denied"},
], ids=["forged_state", "unissued_state", "no_prefix", "state_only", "code_only", "error_only", "error_forged_state",
        "everything_forged"])
def test_forged_callback_does_not_sign_out_an_authorized_session(query):
    b, t, panel = _authorized()
    before = _snapshot(b)
    n_calls = len(t.calls)
    b.query.update({**query, "scope": "x", "authuser": "0"})
    after = b.run(t)
    assert after.read.auth.state is S.AUTHORIZED and after.read.rows == panel.read.rows       # 仍已授權、列還在
    assert after.on_reload and after.on_logout and after.login_url is None
    assert _snapshot(b) == before and b.session[P.SESSION_KEY_TOKENS] is before[P.SESSION_KEY_TOKENS]   # token／讀取結果／紀錄原封不動
    assert len(t.calls) == n_calls                                       # 沒 revoke、沒換 token、沒讀 Sheet
    assert b.query == {}                                                 # 回呼參數一律清掉
    assert methods(t).count(f"POST {P.URL_REVOKE}") == 0


def test_another_browsers_valid_state_does_not_sign_out_the_victim():
    victim, attacker = Browser("victim"), Browser("attacker")
    tv, ta = transport(), transport()
    login(victim, tv)
    attacker_state = attacker.state_of(attacker.run(ta))                 # 攻擊者自己的合法 state（綁攻擊者的 cookie）
    before = _snapshot(victim)
    victim.callback(attacker_state)
    after = victim.run(tv)
    assert after.read.auth.state is S.AUTHORIZED and _snapshot(victim) == before
    assert not any(c.url == P.URL_REVOKE for c in tv.calls)


def test_forged_callback_when_logged_out_still_shows_the_same_error_as_before():
    b = Browser()
    t = transport()
    b.run(t)
    b.callback("ro1.forged")
    panel = b.run(t)
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_CSRF_REJECTED
    assert t.calls == [] and panel.login_url


def test_a_forged_attempt_does_not_burn_the_real_pending_state_so_the_legitimate_callback_still_works():
    b = Browser()
    t = transport()
    first = b.run(t)
    real = b.state_of(first)
    b.callback("ro1.forged")                                             # 偽造一次（失敗）
    forged_panel = b.run(t)
    assert forged_panel.read.auth.state is S.ERROR
    again = b.run(t)                                                     # 失敗態後仍給登入連結（新 nonce）
    new_state = b.state_of(again)
    b.callback(new_state)
    ok_panel = b.run(t)
    assert ok_panel.read.auth.state is S.AUTHORIZED
    assert real != "ro1.forged"


def _second_login_state(b: Browser) -> str:
    """模擬「另一個分頁開了新的登入連結」：以同一瀏覽器的綁定值再發一個合法 state。"""
    return C.issue_login_state(P.binding_hash_from_cookie(b.cookies[P.XSRF_COOKIE_NAME]))


def test_a_legitimate_callback_replaces_the_old_token_and_revokes_it_only_after_the_state_verified():
    b, t, _panel = _authorized()
    old = b.session[P.SESSION_KEY_TOKENS]
    new_state = _second_login_state(b)
    t._routes = [r for r in t._routes if not (r[0] == "POST" and r[1] == P.URL_TOKEN)] + [
        ("POST", P.URL_TOKEN, ok(token_body(access_token="SYNTHETIC_ACCESS_TOKEN_NEW_00000")))]
    n = len(t.calls)
    b.callback(new_state)
    after = b.run(t)
    assert after.read.auth.state is S.AUTHORIZED
    new = b.session[P.SESSION_KEY_TOKENS]
    assert new is not old and new.access_token == "SYNTHETIC_ACCESS_TOKEN_NEW_00000"
    sent = [(c.method, c.url) for c in t.calls[n:]]
    assert sent[0] == ("POST", P.URL_REVOKE) and old.access_token == t.calls[n].form["token"]   # 舊 token 在驗證通過後才撤銷
    assert ("POST", P.URL_TOKEN) in sent and sent[-1][0] == "GET"


def test_a_verified_callback_with_a_bad_exchange_drops_the_old_token_as_before():
    """state 驗證通過之後才算「新一輪授權」：此時換 token 失敗 → 舊 token 已丟（與修復前行為相同；不是偽造連結的情形）。"""
    b, t, _panel = _authorized()
    new_state = _second_login_state(b)
    t._routes = [r for r in t._routes if not (r[0] == "POST" and r[1] == P.URL_TOKEN)] + [
        ("POST", P.URL_TOKEN, C.HttpResponse(400, json.dumps({"error": "invalid_grant"})))]
    b.callback(new_state)
    after = b.run(t)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_TOKEN_EXCHANGE_FAILED
    assert P.SESSION_KEY_TOKENS not in b.session


def test_a_provider_error_callback_with_a_verified_state_does_sign_out():
    b, t, _panel = _authorized()
    new_state = _second_login_state(b)
    b.query.update({"error": "access_denied", "state": new_state})
    after = b.run(t)
    assert after.read.auth.state is S.ERROR and after.read.auth.reason_code == P.REASON_CALLBACK_ERROR
    assert P.SESSION_KEY_TOKENS not in b.session and b.query == {}


def test_verify_callback_is_the_first_gate_and_sends_nothing():
    t = FakeTransport()
    state = C.issue_login_state(BIND_A)
    with pytest.raises(C.SheetReadonlyError) as e:
        C.verify_callback(code=None, state=state, binding_hash=BIND_A)
    assert reason_of(e) == P.REASON_CALLBACK_BAD_PARAMS
    with pytest.raises(C.SheetReadonlyError) as e:
        C.verify_callback(code="c", state=P.STATE_PREFIX + "forged", binding_hash=BIND_A)
    assert reason_of(e) == P.REASON_CSRF_REJECTED
    C.verify_callback(code="c", state=state, binding_hash=BIND_A)           # 合法的通過，且一次性
    with pytest.raises(C.SheetReadonlyError):
        C.verify_callback(code="c", state=state, binding_hash=BIND_A)
    assert t.calls == []


# ════════════════════════════════════════════════════════════════════
# B1 ─ 詞彙改名後仍然「語意一一、不更粗」
# ════════════════════════════════════════════════════════════════════
def test_l0_outcome_module_has_no_identifier_the_ui2_l0_guard_forbids():
    from pathlib import Path
    from tests.test_ui2_batch3 import check_no_oauth_or_sheet
    root = Path(__file__).resolve().parents[1]
    for rel in ("shared/ui2_contract/holdings_read_outcome.py", "shared/ui2_contract/holdings_auth.py",
                "shared/ui2_contract/holdings_reasons.py", "shared/ui2_contract/holdings_panel.py",
                "src/services/ui2/holdings_vm.py"):
        assert check_no_oauth_or_sheet((root / rel).read_text(encoding="utf-8"), rel) == [], rel


def test_the_new_unexpected_error_reason_maps_to_other_and_has_a_category_text():
    from shared.ui2_contract import holdings_auth as H
    assert OUT.outcome_for_reason(P.REASON_UNEXPECTED_ERROR) == OUT.OUTCOME_OTHER
    assert H.category_text_for_reason(P.REASON_UNEXPECTED_ERROR) == H.DRAFT_CATEGORY_OTHER in H.DRAFT_TEXTS
