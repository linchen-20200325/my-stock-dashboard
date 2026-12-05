"""P3 個人持股唯讀接入 —— R1：id_token claims 的「型別異常」一律 fail-closed ＋ 撤銷（假 transport；零網路）。

背景：非作者安全 Gate 指出 `iss` 若是 list／dict（不可雜湊），`iss not in frozenset(...)` 會丟 `TypeError`
→ 未捕捉例外、剛換到的 token 不會被撤銷。修法 `_iss_ok`：先 `isinstance(str)` 再比對。
本檔對每個 claim 灌入各種型別異常（list／dict／bool／數字／空字串／巢狀），斷言：
丟 `SheetReadonlyError`（⛔ 不是 TypeError 等未捕捉例外）、access token 被撤銷剛好一次、沒有任何 GET、沒有回傳 token 物件。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import pytest

from shared import sheet_readonly_oauth_policy as P
from src.data.portfolio import sheet_readonly_client as C
from tests.fixtures.sheet_readonly_fake_transport import (
    SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_ID, FakeTransport, make_id_token, token_body,
)
from tests.test_p3_holdings_client import authorize, reason_of, token_transport

# 不可雜湊／非字串／非預期型別的各式值（⛔ 不含 None：夾具把 None 當「移除該欄」）
_WEIRD_CASES = [
    ("empty-list", []), ("list-with-valid-str", ["https://accounts.google.com"]), ("empty-dict", {}), ("dict", {"a": 1}),
    ("nested-list", [[1]]), ("list-of-dict", [{}]), ("true", True), ("false", False), ("int", 5), ("float", 1.5),
    ("empty-str", ""),
]


def _weird(*, exclude: tuple = ()):
    return [pytest.param(v, id=i) for i, v in _WEIRD_CASES if i not in exclude]


_WEIRD = _weird()


def _assert_rejected_and_revoked(t: FakeTransport, expected_reason: str, exc_info) -> None:
    assert reason_of(exc_info) == expected_reason
    assert [c.form for c in t.calls if c.url == P.URL_REVOKE] == [{"token": SYNTH_ACCESS_TOKEN}]   # 剛換到的 token 被撤銷剛好一次
    assert "GET" not in {c.method for c in t.calls}                                                  # 沒碰 Sheet


@pytest.mark.parametrize("weird", _WEIRD)
def test_iss_of_any_non_string_type_is_rejected_and_revoked_not_a_typeerror(weird):
    t = token_transport(token_body(id_token=make_id_token(iss=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:        # 不是 TypeError：未捕捉例外會讓 pytest.raises 直接失敗
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


@pytest.mark.parametrize("weird", _WEIRD)
def test_aud_of_any_wrong_type_is_rejected_and_revoked(weird):
    t = token_transport(token_body(id_token=make_id_token(aud=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


@pytest.mark.parametrize("weird", _WEIRD)
def test_azp_of_any_wrong_type_with_multi_audience_is_rejected_and_revoked(weird):
    t = token_transport(token_body(id_token=make_id_token(aud=[SYNTH_CLIENT_ID, "other"], azp=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


@pytest.mark.parametrize("weird", _weird(exclude=("true",)))
def test_email_verified_of_any_non_true_type_is_rejected_and_revoked(weird):
    t = token_transport(token_body(id_token=make_id_token(email_verified=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


@pytest.mark.parametrize("weird", _WEIRD)
def test_exp_of_any_non_number_type_is_rejected_and_revoked(weird):
    t = token_transport(token_body(id_token=make_id_token(exp=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


@pytest.mark.parametrize("weird", _WEIRD)
def test_email_of_any_non_string_type_is_not_owner_and_revoked(weird):
    t = token_transport(token_body(id_token=make_id_token(email=weird)))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_NOT_OWNER, e)


@pytest.mark.parametrize("payload", ['[]', '"str"', '5', 'null', 'true'])
def test_non_object_id_token_payload_is_rejected_and_revoked(payload):
    import base64
    seg = base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=")
    t = token_transport(token_body(id_token=f"e30.{seg}."))
    with pytest.raises(C.SheetReadonlyError) as e:
        authorize(t)
    _assert_rejected_and_revoked(t, P.REASON_ID_TOKEN_INVALID, e)


def test_iss_helper_directly_never_raises_for_unhashable_values():
    for v in ([], {}, [[1]], {"a": [1]}, None, 5, True, b"accounts.google.com"):
        assert C._iss_ok(v) is False
    assert C._iss_ok("https://accounts.google.com") and C._iss_ok("accounts.google.com")


def test_valid_claims_still_pass_after_the_fix():
    assert authorize(token_transport()).access_token == SYNTH_ACCESS_TOKEN
