"""【測試夾具】FAKE 專用的畫面元件（No-Fake R23.177：產品沒有它們；只存在於 tests/fixtures，由 harness 接到真殼）。

原本在產品樹的 FAKE-only 顯示碼（Real 軸 `account` 恆為 None，這些永遠不會被 Real 畫出）：
- `account_actions_html`／`_ACCOUNT_STATE_LABEL`（原 `src/ui2/components/html.py`）：👤 帳戶管理動作列（disabled）＋「示意狀態」標示；
- `render_me`（原 `src/ui2/views/me.py` 的帳戶區塊）：在第一屏之後畫帳戶動作列、標題帶 `data-ui2-account`；
- `ACCOUNT_CSS`（原 `src/ui2/shell/css.py` 的 `.ui2-account*` 三條規則）。
內容逐字沿用（FAKE 場景的版面量測與快照因此不變）；⛔ 不得被產品 import（守衛 `tests/test_no_fake_in_product.py`）。
"""
from __future__ import annotations

from html import escape

from shared.ui2_contract.models import PageVM
from src.ui2.components.html import cta_html, first_screen_html
from tests.fixtures.ui2_fake_contract import AccountVM
from src.ui2.views._page import _md, render_cards, render_sections, render_title

#: 帳戶示意態的人話標示（FAKE 場景；⛔ 不是登入證據）。
_ACCOUNT_STATE_LABEL = {"signed_out": "尚未登入", "signed_in": "已登入", "unavailable": "Sheet 讀取失敗"}

#: 原 `css.py` 內緊接在 `.ui2-lookup__add{…}` 之後的三條規則。
ACCOUNT_CSS = (".ui2-account{margin:6px 0}\n"
               ".ui2-account__btns{display:flex;flex-wrap:wrap;gap:6px 10px}\n"
               ".ui2-account__btns .ui2-ctawrap{margin:0}\n")
CSS_ANCHOR = ".ui2-lookup__add{margin:6px 0 2px 0}\n"


def account_actions_html(account: AccountVM) -> str:
    """👤 帳戶／登入切換 skeleton：管理動作列（disabled）＋帳戶狀態標示（FAKE）。⛔ 真 OAuth／Sheet。"""
    btns = "".join(cta_html(a, with_reason=False) for a in account.actions)
    reasons = sorted({a.disabled_reason for a in account.actions if a.disabled_reason})
    note = f'<div class="ui2-cta__reason">{escape("；".join(reasons))}</div>' if reasons else ""
    return (f'<div class="ui2-account" data-ui2-l1="account_actions" '
            f'data-ui2-account="{escape(account.account_state)}">'
            f'<span class="ui2-q">帳戶管理（示意狀態：{escape(_ACCOUNT_STATE_LABEL.get(account.account_state, account.account_state))}）</span>'
            f'<div class="ui2-account__btns">{btns}</div>{note}</div>')


def render_me(vm: PageVM) -> None:
    acc = getattr(vm.context, "account", None)      # 夾具 VM（FakePageContext）才有；Real VM 沒有
    render_title(vm, account=acc.account_state if acc else "")
    _md(first_screen_html(vm.context.first_screen))      # ① 連線狀態 ② 連線異常 ③ 下一步 ④ 主 CTA
    if acc is not None:
        _md(account_actions_html(acc))
    render_cards(vm)
    render_sections(vm)
