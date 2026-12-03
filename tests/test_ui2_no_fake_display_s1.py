"""No-Fake（R23.177）S1：產品畫面層沒有任何 FAKE 專用顯示碼——負控（原有 FAKE 顯示測試的反轉／補強）。

被移除的 FAKE-only 顯示碼（Real 軸 `account` 恆 None、banner 恆 Real）已搬到 `tests/fixtures/ui2_fake_views.py`（夾具由 harness 接到真殼）。
本檔只驗**產品側**：靜態（模組屬性／原始碼）＋行為（把含 FAKE 帳戶的 VM 丟給產品 view，不得畫出帳戶動作列）＋ mutation（接上夾具版就必須被抓到）。
⚠️ 以下為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from src.services.ui2 import data_page as DP
from src.services.ui2 import vm_common
from src.ui2.components import html as H
from src.ui2.shell import css as CSSMOD

ROOT = Path(__file__).resolve().parents[1]
ACCOUNT_MARKERS = ('data-ui2-l1="account_actions"', "data-ui2-account=", "帳戶管理（示意狀態", "ui2-account__btns")


def test_product_html_css_and_me_view_have_no_account_actions():
    assert not hasattr(H, "account_actions_html") and not hasattr(H, "_ACCOUNT_STATE_LABEL")
    assert "ui2-account" not in CSSMOD.CSS and "ui2_dev_surface" not in CSSMOD.CSS and "ui2-dev__head" not in CSSMOD.CSS
    me_src = (ROOT / "src" / "ui2" / "views" / "me.py").read_text(encoding="utf-8")
    assert "account_actions" not in me_src and "vm.context.account" not in me_src


def test_product_data_page_has_no_fake_axis():
    assert not [n for n in dir(DP) if n.startswith("_FAKE") or n == "R_DATA_NOT_WIRED"]
    with pytest.raises(TypeError):
        DP.data_page_canonical()                       # 沒有無計數的示意軸
    with pytest.raises(ValueError):
        DP.data_page_canonical(None)


def test_product_vm_builder_refuses_fake_canonical():
    for c in ({"is_fake": True, "scenario": "real"}, {"is_fake": True, "scenario": "loaded"}, {"is_fake": True}):
        with pytest.raises(ValueError):
            vm_common._banner_for(c)


# ── 行為：把「含 FAKE 帳戶」的 VM 直接交給產品 me view，畫面不得出現帳戶動作列 ──
_SCRIPT_PRODUCT = """
import streamlit as st
from tests.fixtures.ui2_preview_feed import get_preview_page_vm
from src.ui2.views import me
vm = get_preview_page_vm("p4_me", "loaded", account="signed_out")
assert vm.context.account is not None          # 夾具 VM 確實帶了 FAKE 帳戶
me.render(vm)
"""
_SCRIPT_FIXTURE_VIEW = _SCRIPT_PRODUCT.replace("from src.ui2.views import me\n", "from tests.fixtures import ui2_fake_views as me\n") \
    .replace("me.render(vm)", "me.render_me(vm)")


def _blob(script: str) -> str:
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_string(script, default_timeout=60).run(timeout=60)
    assert not at.exception, at.exception
    return "\n".join(m.value for m in at.markdown)


def test_product_me_view_draws_no_account_row_even_for_a_vm_that_carries_one():
    blob = _blob(_SCRIPT_PRODUCT)
    assert "我的" in blob                                              # 確實畫了 me 頁（不是空跑）
    for bad in ACCOUNT_MARKERS:
        assert bad not in blob, bad


def test_teeth_the_fixture_view_does_draw_the_account_row_so_the_detector_can_go_red():
    blob = _blob(_SCRIPT_FIXTURE_VIEW)
    assert 'data-ui2-l1="account_actions"' in blob and "data-ui2-account=" in blob and "示意狀態" in blob
