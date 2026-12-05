"""P3 個人持股唯讀接入 —— 4e：Sheet ID 只來自 secrets，絕不被網址 query 覆寫（假 transport；零網路）。

做法：在網址 query 塞滿看起來像 Sheet ID 的參數（`sheet`、`sheet_id`、`spreadsheetId`…，值是**合法格式**的攻擊者 ID），
再走完整流程（登入回呼 → 讀取 → 手動重讀），斷言：每一個實際送出的 GET 網址都恰好是 secrets 那個 ID 的鎖定網址，
攻擊者 ID 不出現在任何請求（網址／標頭／表單）裡。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import pytest

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from src.data.portfolio import sheet_readonly_client as C
from tests.fixtures.sheet_readonly_fake_transport import HEADER_ROW, SYNTH_SHEET_ID, make_config
from tests.test_p3_holdings_client import VALUES_URL, now, sheet_transport, tokens
from tests.test_p3_holdings_service import Browser, login, transport

ATTACKER_ID = "ATTACKER_SHEET_ID_zzzzzzzzzzzzzzzz"
assert ATTACKER_ID != SYNTH_SHEET_ID and C._SHEET_ID_RX.fullmatch(ATTACKER_ID)     # 格式合法：不是被格式檢查擋掉才通過
SMUGGLED = {"sheet": ATTACKER_ID, "sheet_id": ATTACKER_ID, "sheetId": ATTACKER_ID, "spreadsheet_id": ATTACKER_ID,
            "spreadsheetId": ATTACKER_ID, "id": ATTACKER_ID, "range": "OTHER!A:Z"}


def _no_attacker_anywhere(t) -> None:
    for c in t.calls:
        assert ATTACKER_ID not in c.url and "OTHER" not in c.url
        assert ATTACKER_ID not in repr(c.headers) and ATTACKER_ID not in repr(c.form)


def test_query_smuggled_sheet_id_never_reaches_any_request_through_the_whole_flow():
    b = Browser()
    b.query.update(SMUGGLED)                                         # 登入前就帶著
    t = transport()
    first = b.run(t)
    assert first.login_url and t.calls == []                         # 未登入：0 次網路
    b.callback(b.state_of(first), **SMUGGLED)                        # 回呼網址也夾帶
    panel = b.run(t)
    assert panel.read.auth.state is S.AUTHORIZED
    panel.on_reload()                                                # 手動重讀（第二個 GET）
    b.query.update(SMUGGLED)
    assert b.run(t).read.auth.state is S.AUTHORIZED
    gets = [c.url for c in t.calls if c.method == "GET"]
    assert gets == [VALUES_URL, VALUES_URL]
    _no_attacker_anywhere(t)


def test_query_params_never_influence_the_login_url_either():
    b = Browser()
    b.query.update(SMUGGLED)
    url = b.run(transport()).login_url
    assert ATTACKER_ID not in url and SYNTH_SHEET_ID not in url      # 授權網址本來就不含任何 Sheet ID


def test_l1_read_uses_only_the_config_sheet_id_regardless_of_ambient_inputs():
    """L1 層：`read_portfolio_sheet` 沒有任何管道收 Sheet ID 以外的來源——只看 `cfg.sheet_id`。"""
    t = sheet_transport([HEADER_ROW])
    C.read_portfolio_sheet(tokens(), make_config(), t, now=now)
    assert [c.url for c in t.calls] == [VALUES_URL]
    t2 = sheet_transport([HEADER_ROW])
    C.read_portfolio_sheet(tokens(), make_config(sheet_id=ATTACKER_ID), t2, now=now)   # 對照：換 cfg 才會換網址
    assert t2.calls[0].url == VALUES_URL.replace(SYNTH_SHEET_ID, ATTACKER_ID)


@pytest.mark.parametrize("key", sorted(SMUGGLED))
def test_callback_reader_ignores_every_non_callback_key(key):
    assert C.interpret_callback({key: ATTACKER_ID}) == (None, None, None)
