"""P3 個人持股唯讀接入 —— L0（政策常數＋授權軸契約）單元測試。

只用合成值；零網路。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract import text as T
from shared.ui2_contract.holdings_auth import (
    HoldingRowView, HoldingsAuthState, HoldingsAuthView, HoldingsReadView,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY_SRC = (ROOT / "shared" / "sheet_readonly_oauth_policy.py").read_text(encoding="utf-8")


# ── 守衛 1：scope 恰三個、只讀 ────────────────────────────────────────
def test_requested_scopes_are_exactly_the_three_readonly_ones():
    assert P.REQUESTED_SCOPES == ("https://www.googleapis.com/auth/spreadsheets.readonly", "openid", "email")
    assert P.EXPECTED_SCOPE_SET == frozenset(P.REQUESTED_SCOPES)
    assert len(P.REQUESTED_SCOPES) == 3


def test_no_write_or_drive_scope_string_exists_in_policy_source():
    assert 'auth/spreadsheets"' not in POLICY_SRC            # 寫入 scope（無 .readonly）
    assert "auth/spreadsheets'" not in POLICY_SRC
    assert "auth/drive" not in POLICY_SRC
    for scope in P.REQUESTED_SCOPES:
        assert not scope.endswith("/auth/spreadsheets")


def test_google_normalised_email_alias_is_the_only_alias():
    assert P.SCOPE_ALIASES == {"https://www.googleapis.com/auth/userinfo.email": "email"}


def test_policy_fixed_oauth_parameters():
    assert P.OAUTH_ACCESS_TYPE == "online"
    assert P.OAUTH_INCLUDE_GRANTED_SCOPES == "false"


def test_host_allowlist_is_exactly_three_google_hosts():
    assert P.ALLOWED_HOSTS == {"accounts.google.com", "oauth2.googleapis.com", "sheets.googleapis.com"}


def test_session_keys_are_private_not_ui2_prefixed():
    for key in (P.SESSION_KEY_TOKENS, P.SESSION_KEY_STATE, P.SESSION_KEY_AUTH_VIEW):
        assert key.startswith("_") and not key.startswith("ui2_") and "ui2" not in key


def test_secrets_section_name_and_keys():
    assert P.SECRETS_SECTION == "ui2_holdings_readonly"
    assert set(P.SECRET_REQUIRED_KEYS) == {"client_id", "client_secret", "redirect_uri", "owner_email", "sheet_id"}


def test_sheet_range_matches_existing_worksheet_and_headers():
    from src.data.portfolio.gsheet_portfolio import _HEADERS, _WORKSHEET_NAME
    assert P.SHEET_WORKSHEET == _WORKSHEET_NAME
    assert P.SHEET_RANGE_A1 == f"{_WORKSHEET_NAME}!A:E"
    assert P.SHEET_COLUMN_COUNT == len(_HEADERS) == 5


def test_reason_codes_have_a_single_definition_site_and_policy_reexports_them():
    from shared.ui2_contract import holdings_reasons as R
    own = {k: v for k, v in vars(R).items() if k.startswith("REASON_")}
    assert own and all(getattr(P, k) is v for k, v in own.items())
    assert P.ALL_REASONS is R.ALL_REASONS and P.REASONS_EXPIRED is R.REASONS_EXPIRED
    import ast
    assigned = {t.id for n in ast.parse(POLICY_SRC).body if isinstance(n, ast.Assign) for t in n.targets
                if isinstance(t, ast.Name)}
    assert not any(a.startswith("REASON_") for a in assigned)        # policy 內沒有第二個定義處


def test_every_reason_constant_is_listed_and_snake_case():
    consts = {v for k, v in vars(P).items() if k.startswith("REASON_") and isinstance(v, str)}
    assert consts == set(P.ALL_REASONS)
    assert all(re.fullmatch(r"[a-z0-9_]+", r) for r in consts)


# ── XSRF cookie 解遮罩：與舊 oauth_state 公開前版本逐位元相同 ──────────────────
def _cookie(token: bytes, mask: bytes = b"\x01\x02\x03\x04", ts: str = "1700000000") -> str:
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(token))
    return f"2|{mask.hex()}|{masked.hex()}|{ts}"


@pytest.mark.parametrize("raw", [
    _cookie(b"synthetic-token-bytes-0001"), _cookie(b"x"), _cookie(b"\x00\xff" * 8, mask=b"\xaa\xbb\xcc\xdd"),
    "\"" + _cookie(b"quoted") + "\"", "", None, 123, "1|aa|bb|1", "2|zz|bb|1", "2|01020304||1", "2|0102|0a|1",
    "2|01020304|0a0b|notint", "2|01020304|0a0b",
])
def test_xsrf_decode_parity_with_legacy_private_decoder(raw):
    pytest.importorskip("streamlit")                         # 舊檔模組層 import streamlit
    from src.data.portfolio import oauth_state as legacy
    assert P.decode_xsrf_cookie_token(raw) == legacy._decode_xsrf_token(raw)


def test_binding_hash_is_stable_across_masks_and_none_when_unparseable():
    token = b"same-browser-token"
    a = P.binding_hash_from_cookie(_cookie(token, mask=b"\x01\x02\x03\x04"))
    b = P.binding_hash_from_cookie(_cookie(token, mask=b"\x09\x08\x07\x06"))
    assert a == b and a and re.fullmatch(r"[0-9a-f]{64}", a)
    assert P.binding_hash_from_cookie(_cookie(b"another-browser")) != a
    assert P.binding_hash_from_cookie("garbage") is None and P.binding_hash_from_cookie(None) is None


def test_cookie_name_is_streamlit_xsrf():
    assert P.XSRF_COOKIE_NAME == "_streamlit_xsrf"


# ── L0 契約：HoldingsAuthView／HoldingsReadView ────────────────────────
def test_views_are_frozen_and_have_no_token_or_secret_field():
    for cls in (HoldingsAuthView, HoldingRowView, HoldingsReadView):
        assert dataclasses.is_dataclass(cls) and cls.__dataclass_params__.frozen
        names = {f.name for f in dataclasses.fields(cls)}
        assert not any(w in n for n in names for w in ("token", "secret", "password", "email", "sheet_id", "auth_code"))
        assert "code" not in names
    view = HoldingsAuthView(HoldingsAuthState.LOGGED_OUT)
    with pytest.raises(dataclasses.FrozenInstanceError):
        view.state = HoldingsAuthState.AUTHORIZED  # type: ignore[misc]


def test_exactly_six_auth_states_and_they_are_not_data_semantic_states():
    from shared.ui2_contract.models import CapabilityState, FieldState, JudgementState
    assert [s.name for s in HoldingsAuthState] == ["UNCONFIGURED", "LOGGED_OUT", "AUTHORIZING", "AUTHORIZED",
                                                   "EXPIRED", "ERROR"]
    for other in (FieldState, JudgementState, CapabilityState):
        assert not ({s.value for s in HoldingsAuthState} & {s.value for s in other})
    assert len(list(FieldState)) == 5                         # 授權軸沒有變成第六個資料語意態


def test_error_and_expired_require_a_known_reason_code():
    with pytest.raises(ValueError):
        HoldingsAuthView(HoldingsAuthState.ERROR)
    with pytest.raises(ValueError):
        HoldingsAuthView(HoldingsAuthState.EXPIRED)
    with pytest.raises(ValueError):
        HoldingsAuthView(HoldingsAuthState.ERROR, "not-a-reason")
    with pytest.raises(ValueError):
        HoldingsAuthView(HoldingsAuthState.AUTHORIZED, P.REASON_HTTP_403)
    with pytest.raises(TypeError):
        HoldingsAuthView("authorized")  # type: ignore[arg-type]


@pytest.mark.parametrize("state,reason", [
    (HoldingsAuthState.UNCONFIGURED, P.REASON_DISABLED), (HoldingsAuthState.LOGGED_OUT, None),
    (HoldingsAuthState.AUTHORIZING, None), (HoldingsAuthState.EXPIRED, P.REASON_TOKEN_EXPIRED),
    (HoldingsAuthState.ERROR, P.REASON_NOT_OWNER),
])
def test_unauthorized_states_can_never_carry_rows_or_counts(state, reason):
    auth = HoldingsAuthView(state, reason)
    HoldingsReadView(auth)                                    # 空的可以
    row = HoldingRowView("2330", 1.0, 600.0)
    for kwargs in ({"rows": (row,), "rows_seen": 1}, {"rows_seen": 1}, {"rows_dropped": 1},
                   {"read_at": "2026-12-04T00:00:00Z"}):
        with pytest.raises(ValueError):
            HoldingsReadView(auth, **kwargs)


def test_authorized_row_count_accounting_is_enforced():
    auth = HoldingsAuthView(HoldingsAuthState.AUTHORIZED)
    row = HoldingRowView("2330", 1.0, 600.0)
    HoldingsReadView(auth, rows=(row,), rows_seen=3, rows_dropped=2)
    with pytest.raises(ValueError):
        HoldingsReadView(auth, rows=(row,), rows_seen=3, rows_dropped=1)
    with pytest.raises(ValueError):
        HoldingsReadView(auth, rows=(row,), rows_seen=1, rows_dropped=-0 - 1)


@pytest.mark.parametrize("lots,avg", [(0, 1.0), (-1, 1.0), (1.0, float("nan")), (float("inf"), 1.0), (True, 1.0),
                                      ("1", 1.0)])
def test_row_rejects_zero_negative_nonfinite_and_non_numbers(lots, avg):
    with pytest.raises(ValueError):
        HoldingRowView("2330", lots, avg)


def test_row_missing_value_is_none_not_zero_and_ticker_required():
    row = HoldingRowView("0050", None, 130.5)
    assert row.lots is None
    with pytest.raises(ValueError):
        HoldingRowView("  ", 1.0, 1.0)


# ── 字樣：借用既有字樣；新字樣只能是 DRAFT；未登入不出現值／0 檔／持股 ─────────────
def _view(state, reason=None, rows=(), seen=None, dropped=0, read_at=None):
    seen = len(rows) + dropped if seen is None else seen
    return HoldingsReadView(HoldingsAuthView(state, reason), rows, seen, dropped, read_at)


def test_status_text_mapping_reuses_existing_literals_only():
    S = HoldingsAuthState
    assert H.holdings_status_text(_view(S.UNCONFIGURED, P.REASON_NOT_CONFIGURED)) is None   # 沿用現行畫面
    for state in (S.LOGGED_OUT, S.AUTHORIZING):
        assert H.holdings_status_text(_view(state)) == T.TEXT_MISSING_NOT_FETCHED == "⬜ 資料未取得"
    assert H.holdings_status_text(_view(S.EXPIRED, P.REASON_HTTP_401)) == "⬜ 資料未取得"
    err = H.holdings_status_text(_view(S.ERROR, P.REASON_HTTP_403))
    assert err.startswith("🔴 來源目前不可用") and err.endswith(H.DRAFT_CATEGORY_PERMISSION)
    assert H.holdings_status_text(_view(S.AUTHORIZED)) == T.TEXT_MISSING_NOT_READY == "⬜ 資料未備"
    with_rows = _view(S.AUTHORIZED, rows=(HoldingRowView("2330", 1.0, 600.0),))
    assert H.holdings_status_text(with_rows) is None


def test_zero_rows_never_says_zero_holdings():
    text = H.holdings_status_text(_view(HoldingsAuthState.AUTHORIZED))
    for bad in ("0 檔", "0檔", "沒有持股", "無持股", "0%", "0.0"):
        assert bad not in text


def test_unauthorized_texts_contain_no_numbers_or_holdings_words():
    S = HoldingsAuthState
    views = [_view(S.UNCONFIGURED, P.REASON_DISABLED), _view(S.LOGGED_OUT), _view(S.AUTHORIZING),
             _view(S.EXPIRED, P.REASON_TOKEN_EXPIRED), _view(S.ERROR, P.REASON_NOT_OWNER)]
    for v in views:
        blob = " ".join(x for x in (H.holdings_status_text(v), H.holdings_detail_text(v)) if x)
        assert not re.search(r"\d", blob), blob
        assert "持股" not in blob.replace(H.DRAFT_LABEL_LOGIN, "")


def test_error_category_text_covers_required_cases_and_unknown_is_generic():
    assert H.category_text_for_reason(P.REASON_NOT_OWNER) == "此帳號非指定擁有者"
    assert H.category_text_for_reason(P.REASON_HTTP_429) == H.DRAFT_CATEGORY_RATE_LIMIT
    assert H.category_text_for_reason(P.REASON_HTTP_404) == H.DRAFT_CATEGORY_NOT_FOUND
    assert H.category_text_for_reason(P.REASON_HEADER_MISMATCH) == H.DRAFT_CATEGORY_SCHEMA
    assert H.category_text_for_reason("zzz") == H.category_text_for_reason(None) == H.DRAFT_CATEGORY_OTHER
    for reason in P.ALL_REASONS:                              # 每個原因碼都有（不丟例外的）類別字樣
        assert H.category_text_for_reason(reason) in H.DRAFT_TEXTS


def test_relogin_hint_only_for_expired():
    S = HoldingsAuthState
    assert H.holdings_detail_text(_view(S.EXPIRED, P.REASON_HTTP_401)) == H.DRAFT_TEXT_RELOGIN == "請重新登入"
    for v in (_view(S.LOGGED_OUT), _view(S.AUTHORIZING), _view(S.AUTHORIZED), _view(S.ERROR, P.REASON_NETWORK),
              _view(S.UNCONFIGURED, P.REASON_DISABLED)):
        assert H.holdings_detail_text(v) is None


def _non_doc_non_raise_cjk_constants(source: str) -> list[str]:
    """模組內（扣掉 docstring 與 raise 內的錯誤訊息）所有含中日韓字元的字串常數。"""
    import ast
    tree = ast.parse(source)
    skip: set[int] = set()
    for node in ast.walk(tree):
        if (isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)):
            skip.add(id(node.body[0].value))
        if isinstance(node, ast.Raise):
            skip.update(id(n) for n in ast.walk(node))
    # QA M2 加嚴（只增不減）：除了含中日韓表意字元的常數（原條件），**獨立的**（不在 f-string 內）全形標點／片段常數也算
    # （例：`（lots `）——否則「沒有表意字元的客戶可見片段」會繞過這條守衛。
    in_fstring = {id(c) for j in ast.walk(tree) if isinstance(j, ast.JoinedStr) for c in ast.walk(j)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip
            and (re.search(r"[\u4e00-\u9fff]", n.value)
                 or (id(n) not in in_fstring and re.search(r"[\u3000-\u303f\uff00-\uffef]", n.value)))]


def test_all_new_literals_in_holdings_auth_are_named_draft_constants():
    """新增外露字串只能是 `DRAFT_*` 常數；`DRAFT_TEXTS` 與實際常數一致（PR 描述待審清單的來源）。"""
    drafts = {k: v for k, v in vars(H).items() if k.startswith("DRAFT_") and isinstance(v, str) and k != "DRAFT_TEXTS"}
    assert set(drafts.values()) == set(H.DRAFT_TEXTS) and len(drafts) == len(H.DRAFT_TEXTS)
    src = (ROOT / "shared" / "ui2_contract" / "holdings_auth.py").read_text(encoding="utf-8")
    assert sorted(_non_doc_non_raise_cjk_constants(src)) == sorted(H.DRAFT_TEXTS)


def test_non_draft_literal_guard_has_teeth():
    src = (ROOT / "shared" / "ui2_contract" / "holdings_auth.py").read_text(encoding="utf-8")
    injected = src + "\nSNEAKY = '未審核的新字樣'\n"
    assert "未審核的新字樣" in _non_doc_non_raise_cjk_constants(injected)
    assert "（sneaky " in _non_doc_non_raise_cjk_constants(src + "\nSNEAKY2 = '（sneaky '\n")      # M2：無表意字元的全形片段也要被抓


def test_holdings_auth_never_references_capability_marker_text():
    """UNCONFIGURED 沿用現行畫面；本檔不得自行引用 capability 字樣或常數（既有守衛 `check_capability_marker_scope` 的允許清單不擴張）。"""
    import ast
    src = (ROOT / "shared" / "ui2_contract" / "holdings_auth.py").read_text(encoding="utf-8")
    from tests.test_ui2_guards import check_capability_marker_scope
    assert check_capability_marker_scope(src, "shared/ui2_contract/holdings_auth.py") == []
    names = {n.attr if isinstance(n, ast.Attribute) else n.id for n in ast.walk(ast.parse(src))
             if isinstance(n, (ast.Name, ast.Attribute))}
    assert not names & {"NOT_PROVIDED", "TEXT_NOT_PROVIDED", "TEXT_NOT_PROVIDED_AGGREGATOR", "CapabilityState"}
