"""P3 個人持股唯讀接入 Phase 3 —— 讀取「結局」詞彙（L0）與 L3 讀取紀錄（`HoldingsReadRecord`；結局＋原因碼＋簡單計數）測試。

規格需求 2／3／4：
- 原因碼與資料層分類一一對映、不得更粗（登入、權限、找不到、配額、網路、表頭不得合併）；
- 補三歸類：401／token 失效 → 須重新登入（`login_required`）；「未設定」與 `other` 分開；「整張空表」與「ok 但 0 列」分開記錄（暫不對 adapter 結局）；
- 每個非 ok 結局都不產生 `[]`、0 持股或任何持股數量字樣（L1 回傳、L3 面板、VM 輸出三處負控）。
全部假 transport；零網路；沒有真帳號／Sheet／secrets。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import dataclasses
import re

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract import holdings_auth as H
from shared.ui2_contract import holdings_reasons as R
from shared.ui2_contract import text as T
from shared.ui2_contract import holdings_read_outcome as OUT
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from shared.ui2_contract.pages import P4_HOLD, P4_ME
from src.data.portfolio import sheet_readonly_client as C
from src.services import ui2_holdings_readonly_service as SVC
from src.services.ui2 import holdings_vm as HV
from src.services.ui2.real_canonical import RealFeedSnapshot
from tests.fixtures.sheet_readonly_fake_transport import (
    HEADER_ROW, SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_SECRET, SYNTH_NOW, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID, make_id_token, ok,
    token_body,
)
from tests.test_p3_holdings_service import VALUES_PREFIX, Browser, login, transport

SNAP = RealFeedSnapshot.of(None, "Exception", None, "Exception", kbar_error="Exception", kbar_days=60)
CLEAN_VALUES = [HEADER_ROW, ["甲", "2330", "3", "600.5", ""], ["甲", "0050", "10", "150", ""], ["乙", "00878", "5", "21.5", ""]]
#: 不得出現在「沒有持股可講」之畫面上的字樣（規格：不產生 0 持股或任何持股數量字樣）。
ZERO_HOLDING_CLAIMS = ("0 檔", "0檔", "零檔", "無持股", "沒有持股", "空倉", "持股為零", "零持股", "持股 0", "0%", "[]")
TICKERS = ("2330", "0050", "00878")


def _read_scenario(values=None, **kw):
    b = Browser()
    t = transport(values=values if values is not None else CLEAN_VALUES, **kw)
    return b, login(b, t), t


def _sc_network():
    b = Browser()
    t = transport()
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, [ConnectionError(SYNTH_ACCESS_TOKEN)])]
    return b, login(b, t), t


def _sc_token_expired():
    b, panel, t = _read_scenario()
    b.clock = b.session[P.SESSION_KEY_TOKENS].expires_at - P.TOKEN_EXPIRY_LEEWAY_SEC
    return b, b.run(t), t


def _sc_logged_out():
    b, t = Browser(), transport()
    return b, b.run(t), t


def _sc_no_binding():
    b, t = Browser(), transport()
    b.cookies = {}
    return b, b.run(t), t


def _sc_csrf():
    b, t = Browser(), transport()
    b.run(t)
    b.callback("not-the-issued-state")
    return b, b.run(t), t


#: 場景名 → (建構, 預期結局, 預期原因碼)。涵蓋 P3 會產生的每一個結局。
SCENARIOS = {
    "ok_rows": (lambda: _read_scenario(), OUT.OUTCOME_OK, None),
    "ok_header_only_zero_rows": (lambda: _read_scenario(values=[HEADER_ROW]), OUT.OUTCOME_OK, None),
    "empty_whole_sheet": (lambda: _read_scenario(values=[]), OUT.OUTCOME_EMPTY, None),
    "logged_out": (_sc_logged_out, OUT.OUTCOME_LOGIN_REQUIRED, R.REASON_LOGGED_OUT),
    "http_401": (lambda: _read_scenario(sheet_status=401), OUT.OUTCOME_LOGIN_REQUIRED, R.REASON_HTTP_401),
    "token_expired": (_sc_token_expired, OUT.OUTCOME_LOGIN_REQUIRED, R.REASON_TOKEN_EXPIRED),
    "http_403": (lambda: _read_scenario(sheet_status=403), OUT.OUTCOME_PERMISSION_DENIED, R.REASON_HTTP_403),
    "http_404": (lambda: _read_scenario(sheet_status=404), OUT.OUTCOME_SHEET_NOT_FOUND, R.REASON_HTTP_404),
    "http_429": (lambda: _read_scenario(sheet_status=429), OUT.OUTCOME_QUOTA_EXCEEDED, R.REASON_HTTP_429),
    "network": (_sc_network, OUT.OUTCOME_NETWORK, R.REASON_NETWORK),
    "header_mismatch": (lambda: _read_scenario(values=[["name", "ticker"], ["甲", "2330"]]),
                        OUT.OUTCOME_SCHEMA_MISMATCH, R.REASON_HEADER_MISMATCH),
    "http_500": (lambda: _read_scenario(sheet_status=500), OUT.OUTCOME_OTHER, R.REASON_HTTP_5XX),
    "http_400_looks_like_missing_worksheet": (lambda: _read_scenario(sheet_status=400), OUT.OUTCOME_OTHER, R.REASON_HTTP_OTHER),
    "not_owner": (lambda: _read_scenario(token=token_body(id_token=make_id_token(email="intruder@example.invalid"))),
                  OUT.OUTCOME_NOT_OWNER, R.REASON_NOT_OWNER),
    "scope_mismatch": (lambda: _read_scenario(token=token_body(scope="https://www.googleapis.com/auth/spreadsheets openid email")),
                       OUT.OUTCOME_AUTH_FAILED, R.REASON_SCOPE_MISMATCH),
    "csrf_rejected": (_sc_csrf, OUT.OUTCOME_AUTH_FAILED, R.REASON_CSRF_REJECTED),
    "no_browser_binding": (_sc_no_binding, OUT.OUTCOME_AUTH_FAILED, R.REASON_NO_BROWSER_BINDING),
}
DATA_READ = (OUT.OUTCOME_OK, OUT.OUTCOME_EMPTY)
NON_DATA_SCENARIOS = [k for k, v in SCENARIOS.items() if v[1] not in DATA_READ]


def flat(obj) -> str:
    return repr(obj)


# ════════════════════════════════════════════════════════════════════
# L0 詞彙：對映完整、不更粗
# ════════════════════════════════════════════════════════════════════
def test_every_reason_code_has_an_outcome_and_nothing_else():
    assert set(OUT.OUTCOME_BY_REASON) == set(R.ALL_REASONS)
    assert set(OUT.OUTCOME_BY_REASON.values()) <= set(OUT.ALL_OUTCOMES)


def test_outcomes_are_not_coarser_than_the_data_layer_classes():
    distinct = {
        "login": R.REASON_HTTP_401, "permission": R.REASON_HTTP_403, "not_found": R.REASON_HTTP_404,
        "quota": R.REASON_HTTP_429, "network": R.REASON_NETWORK, "schema": R.REASON_HEADER_MISMATCH,
        "not_configured": R.REASON_NOT_CONFIGURED, "other": R.REASON_HTTP_5XX,
    }
    outcomes = {k: OUT.outcome_for_reason(v) for k, v in distinct.items()}
    assert len(set(outcomes.values())) == len(distinct), outcomes                        # 八類互不合併


def test_requirement3_three_reclassifications():
    for reason in (R.REASON_HTTP_401, R.REASON_TOKEN_EXPIRED, R.REASON_LOGGED_OUT):       # 401／token 失效／尚未登入 → 須重新登入
        assert OUT.outcome_for_reason(reason) == OUT.OUTCOME_LOGIN_REQUIRED
    for reason in (R.REASON_NOT_CONFIGURED, R.REASON_DISABLED, R.REASON_CONFIG_INVALID):  # 未設定 ≠ other
        assert OUT.outcome_for_reason(reason) == OUT.OUTCOME_NOT_CONFIGURED != OUT.OUTCOME_OTHER
    assert OUT.OUTCOME_EMPTY != OUT.OUTCOME_OK                                            # 整張空表 ≠ ok 的 0 列（0 列由 rows_seen == 0 表示）
    assert "refresh" not in " ".join(OUT.ALL_OUTCOMES)                                    # P3 不用 refresh token：沒有「refresh 失敗」這一類


def test_unknown_reason_fails_loud_instead_of_guessing_other():
    for bad in ("brand_new_reason", "", None):
        with pytest.raises(ValueError):
            OUT.outcome_for_reason(bad)


def test_outcome_strings_never_reach_the_screen_vocabulary():
    for text in H.DRAFT_TEXTS:
        assert text not in OUT.ALL_OUTCOMES
    assert not any(o in " ".join(H.DRAFT_TEXTS) for o in OUT.ALL_OUTCOMES if "_" in o)


# ════════════════════════════════════════════════════════════════════
# L3：每個場景都留下完整紀錄，且結局＝詞彙對映
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_every_scenario_leaves_the_expected_outcome_and_reason(name):
    build, outcome, reason = SCENARIOS[name]
    b, _panel, _t = build()
    rec = SVC.read_record(b.session)
    assert rec is not None and rec.outcome == outcome and rec.reason_code == reason, (name, rec)
    assert rec.outcome not in OUT.OUTCOMES_NOT_PRODUCED


def test_scenarios_cover_every_outcome_p3_can_produce():
    produced = {v[1] for v in SCENARIOS.values()} | {OUT.OUTCOME_NOT_CONFIGURED}           # not_configured＝設定層（旗標關）；見下一個測試
    assert produced == set(OUT.ALL_OUTCOMES) - set(OUT.OUTCOMES_NOT_PRODUCED)
    assert set(OUT.OUTCOMES_NOT_PRODUCED) == {OUT.OUTCOME_NOT_SELECTED, OUT.OUTCOME_TAB_MISSING}


def test_unconfigured_leaves_no_session_record_but_the_reason_maps_to_not_configured():
    b = Browser()
    SVC.run_holdings_readonly(transport=None, now=b.now, section={"enabled": False}, session=b.session,
                              query_params=b.query, cookies=b.cookies)
    assert b.session == {} and SVC.read_record(b.session) is None                          # 旗標關：不碰 session（既有守衛 14）
    for section in (None, {}, {"enabled": False}):
        cfg, why = C.parse_config(section)
        assert cfg is None and OUT.outcome_for_reason(why) == OUT.OUTCOME_NOT_CONFIGURED


def test_ok_record_keeps_simple_counts_from_the_same_read():
    b, panel, _t = _read_scenario(values=[HEADER_ROW, ["甲", "2330", "1", "1", ""], ["甲", "0050", "", "9", ""],
                                          ["甲", "2330", "x", "1", ""], ["乙", "9999", "nan", "1", ""],
                                          ["", "", "", "", ""], ["甲", "", "1", "1", ""], ["甲", "2330", "2", "2", ""]])
    rec = SVC.read_record(b.session)
    # 手算：非空白列 6（整列空白那列不算）；顯示 3 列（2330／0050［缺張數留 None］／2330）；不顯示 3 列＝x 非數值、nan 非有限、空白 ticker
    assert (rec.outcome, rec.reason_code) == (OUT.OUTCOME_OK, None)
    assert (rec.rows_seen, rec.rows_dropped) == (6, 3)
    assert rec.portfolio_name_count == 1                                                    # 只揭露：可顯示列涉及的組合名數（乙只有 nan 那列，不顯示）
    # 紀錄與畫面的計數出自同一次讀取，不得各算各的
    assert (panel.read.rows_seen, panel.read.rows_dropped) == (rec.rows_seen, rec.rows_dropped)
    assert [r.ticker for r in panel.read.rows] == ["2330", "0050", "2330"]
    assert not hasattr(rec, "tally") and not hasattr(rec, "unnamed_rows")                   # 撤回 tally 層：不留分類殘骸


def test_empty_whole_sheet_and_header_only_are_recorded_separately():
    be, pe, _ = _read_scenario(values=[])
    bz, pz, _ = _read_scenario(values=[HEADER_ROW])
    re_, rz = SVC.read_record(be.session), SVC.read_record(bz.session)
    assert (re_.outcome, rz.outcome) == (OUT.OUTCOME_EMPTY, OUT.OUTCOME_OK)
    assert re_.rows_seen == 0 == rz.rows_seen and re_.rows_dropped == 0 == rz.rows_dropped   # 計數相同，所以分開記錄靠結局
    assert pe.read == dataclasses.replace(pz.read, read_at=pe.read.read_at)                  # 畫面兩者相同（都是已授權 0 列＝⬜ 資料未備）


def test_header_mismatch_record_has_unknown_counts_not_zero():
    b, _p, _t = SCENARIOS["header_mismatch"][0]()
    rec = SVC.read_record(b.session)
    assert (rec.outcome, rec.reason_code) == (OUT.OUTCOME_SCHEMA_MISMATCH, R.REASON_HEADER_MISMATCH)
    assert (rec.rows_seen, rec.rows_dropped, rec.portfolio_name_count) == (None, None, None)   # 未知，不是 0


def test_record_follows_the_current_state_through_reload_failure_recovery_and_logout():
    b = Browser()
    t = transport()
    panel = login(b, t)
    assert SVC.read_record(b.session).outcome == OUT.OUTCOME_OK
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, C.HttpResponse(503, "{}"))]
    panel.on_reload()
    failed = b.run(t)
    rec = SVC.read_record(b.session)
    assert failed.read.auth.state is S.ERROR and (rec.outcome, rec.reason_code) == (OUT.OUTCOME_OTHER, R.REASON_HTTP_5XX)
    assert (rec.rows_seen, rec.rows_dropped, rec.portfolio_name_count) == (None, None, None)   # 前一次成功的計數不會殘留在失敗紀錄裡
    t._routes = [r for r in t._routes if r[0] != "GET"] + [("GET", VALUES_PREFIX, ok({"values": CLEAN_VALUES}))]
    failed.on_reload()
    assert b.run(t).read.auth.state is S.AUTHORIZED and SVC.read_record(b.session).outcome == OUT.OUTCOME_OK
    b.run(t).on_logout()
    assert SVC.read_record(b.session) is None                                                # 登出：session 內沒有任何殘留
    after = b.run(t)
    assert after.read.auth.state is S.LOGGED_OUT
    assert (SVC.read_record(b.session).outcome, SVC.read_record(b.session).reason_code) == (
        OUT.OUTCOME_LOGIN_REQUIRED, R.REASON_LOGGED_OUT)


def test_no_binding_record_is_replaced_once_the_cookie_is_back():
    b, t = Browser(), transport()
    saved = b.cookies
    b.cookies = {}
    b.run(t)
    assert SVC.read_record(b.session).reason_code == R.REASON_NO_BROWSER_BINDING
    b.cookies = saved
    assert b.run(t).read.auth.state is S.LOGGED_OUT
    assert SVC.read_record(b.session).reason_code == R.REASON_LOGGED_OUT                      # 舊的失敗紀錄不殘留


def test_flag_turned_off_drops_the_record_too():
    b, panel, t = _read_scenario()
    assert SVC._KEY_RECORD in b.session and SVC._KEY_RECORD in SVC.PRIVATE_KEYS
    SVC.run_holdings_readonly(transport=t, now=b.now, section={"enabled": False}, session=b.session, query_params=b.query,
                              cookies=b.cookies)
    assert SVC.read_record(b.session) is None and not any(k in b.session for k in SVC.PRIVATE_KEYS)


def test_two_sessions_keep_independent_records():
    a, _pa, _ = _read_scenario()
    c, _pc, _ = _read_scenario(sheet_status=403)
    assert SVC.read_record(a.session).outcome == OUT.OUTCOME_OK
    assert SVC.read_record(c.session).outcome == OUT.OUTCOME_PERMISSION_DENIED
    assert SVC.read_record(a.session) is not SVC.read_record(c.session)


def test_record_repr_and_session_values_carry_no_token_secret_email_sheet_id_or_holdings():
    for name in SCENARIOS:
        b, panel, _t = SCENARIOS[name][0]()
        rec = SVC.read_record(b.session)
        for needle in (SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID, *TICKERS, "600.5"):
            assert needle not in repr(rec), (name, needle)                                       # 紀錄本身：憑證與持股明細都不在 repr
        for needle in (SYNTH_ACCESS_TOKEN, SYNTH_CLIENT_SECRET, SYNTH_OWNER_EMAIL, SYNTH_SHEET_ID):
            assert needle not in repr(panel), (name, needle)                                     # 面板可以有持股（ok 時），但不得有憑證
        assert not any("token" in f.name for f in dataclasses.fields(rec))


# ════════════════════════════════════════════════════════════════════
# 紀錄的不變量（型別層面放不進假資料）
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("build", [
    lambda: SVC.HoldingsReadRecord("brand_new"),
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_NOT_SELECTED, R.REASON_NOT_CONFIGURED),               # P3 不產生
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_TAB_MISSING, R.REASON_HTTP_OTHER),
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK),                                                   # ok 沒有計數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK, R.REASON_HTTP_401, 1, 0, 1),                       # ok 帶原因碼
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, 1, 0),                                       # ok 缺組合名數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, 1, 2, 1),                                    # 丟列數大於讀到的列數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, -1, 0, 0),                                   # 負數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, True, 0, 0),                                 # bool 不是計數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_EMPTY, None, 1, 0, 0),                                 # empty 但有列
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_LOGIN_REQUIRED),                                       # 非資料讀取沒有原因碼
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_LOGIN_REQUIRED, R.REASON_HTTP_403),                    # 原因碼與結局不一致
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_PERMISSION_DENIED, R.REASON_HTTP_403, 1, 0, 1),        # 失敗結局不得帶計數
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_NETWORK, R.REASON_NETWORK, 0, 0, 0),                   # 失敗結局的計數是未知，不是 0
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_NETWORK, R.REASON_NETWORK, None, None, 0),
    lambda: SVC.HoldingsReadRecord(OUT.OUTCOME_SCHEMA_MISMATCH, R.REASON_HEADER_MISMATCH, 1, 0, 1),   # 表頭不符：沒有任何計數
])
def test_record_rejects_fabricated_combinations(build):
    with pytest.raises(ValueError):
        build()


def test_record_accepts_the_legitimate_combinations():
    ok_rec = SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, 3, 1, 1)
    assert (ok_rec.rows_seen, ok_rec.rows_dropped, ok_rec.portfolio_name_count) == (3, 1, 1)
    assert SVC.HoldingsReadRecord(OUT.OUTCOME_OK, None, 0, 0, 0).rows_seen == 0                     # 只有表頭
    assert SVC.HoldingsReadRecord(OUT.OUTCOME_EMPTY, None, 0, 0, 0).outcome == OUT.OUTCOME_EMPTY      # 整張空表
    assert SVC.HoldingsReadRecord(OUT.OUTCOME_SCHEMA_MISMATCH, R.REASON_HEADER_MISMATCH).rows_seen is None


# ════════════════════════════════════════════════════════════════════
# 負控（規格需求 4）：非 ok 結局永不產生 []／0 持股／持股數量字樣
# ════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("name", NON_DATA_SCENARIOS)
def test_negative_control_non_ok_l3_panel_has_no_rows_no_counts_and_never_authorized(name):
    b, panel, _t = SCENARIOS[name][0]()
    assert panel.read.auth.state is not S.AUTHORIZED
    assert panel.read.rows == () and (panel.read.rows_seen, panel.read.rows_dropped, panel.read.read_at) == (0, 0, None)
    rec = SVC.read_record(b.session)
    assert (rec.rows_seen, rec.rows_dropped, rec.portfolio_name_count) == (None, None, None)  # 未知，不是 0
    assert not any(k in b.session for k in (SVC._KEY_READ,))                                  # 沒有殘留的讀取結果


@pytest.mark.parametrize("name", NON_DATA_SCENARIOS)
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_negative_control_non_ok_vm_output_has_no_holding_quantity_wording(name, page):
    b, panel, _t = SCENARIOS[name][0]()
    text = flat(HV.get_holdings_page_vm(page, SNAP, panel.read))
    for needle in (*ZERO_HOLDING_CLAIMS, *TICKERS, "600.5", "lots", "avg_price", H.DRAFT_TEXT_CONNECTED_READONLY, H.DRAFT_TEXT_ROWS_DROPPED):
        assert needle not in text, (name, page, needle)
    rec = SVC.read_record(b.session)
    for code in {rec.outcome, rec.reason_code}:
        assert code not in text, (name, code)                                                   # 結局與原因碼都不上畫面
    assert re.search(r"[0０]\s*檔", text) is None


@pytest.mark.parametrize("name", ["ok_header_only_zero_rows", "empty_whole_sheet"])
@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_negative_control_authorized_with_zero_rows_says_not_ready_never_zero_holdings(name, page):
    b, panel, _t = SCENARIOS[name][0]()
    vm_text = flat(HV.get_holdings_page_vm(page, SNAP, panel.read))
    assert panel.read.auth.state is S.AUTHORIZED and panel.read.rows == ()
    if page == P4_HOLD:
        assert T.TEXT_MISSING_NOT_READY in vm_text
    for needle in (*ZERO_HOLDING_CLAIMS, *TICKERS):
        assert needle not in vm_text, (name, page, needle)
    canonical = HV.apply_holdings(HV.real_canonical(page, SNAP), panel.read)
    for spec in [canonical["current_state"], *canonical["cards"]]:
        assert spec.get("value") not in (0, 0.0, "0", "0 檔", "0%", "0.0", [], ())


@pytest.mark.parametrize("status", [401, 403, 404, 429, 500, 400])
def test_negative_control_l1_non_ok_http_returns_no_result_object(status):
    from tests.test_p3_holdings_counts import FakeTransport, NOW, _tokens
    from src.data.portfolio.sheet_readonly_client import HttpResponse
    from tests.fixtures.sheet_readonly_fake_transport import make_config
    t = FakeTransport().route("GET", P.URL_SHEETS_VALUES_PREFIX, HttpResponse(status, '{"values": []}'))   # 就算本文是合法的空清單
    with pytest.raises(C.SheetReadonlyError):
        C.read_portfolio_sheet(_tokens(), make_config(), t, now=NOW)                                         # 只能丟例外；⛔ 不回 []


def test_l1_never_returns_an_empty_list_for_a_failed_read_even_with_a_valid_empty_body():
    # 200＋合法本文的「空」不是失敗：它是 ok／empty 結局（有 header_state、計數 0）；失敗只會丟例外
    from tests.test_p3_holdings_counts import p3_read
    res = p3_read([])
    assert res.header_state == "empty" and res.records == () and (res.rows_seen, res.rows_dropped) == (0, 0)


def test_the_account_of_vocabulary_is_consistent_with_the_sample_tickers():
    # 守衛自身不空轉：樣本表確實含這些代號，成功場景的畫面確實看得到它們（否則上面的「不得出現」會是假綠燈）
    b, panel, _t = SCENARIOS["ok_rows"][0]()
    shown = flat(HV.get_holdings_page_vm(P4_HOLD, SNAP, panel.read))
    assert all(t in shown for t in TICKERS)
    assert SYNTH_NOW > 0
