"""NUI2-ACC-MISSING-STALE-FAILURE（tests-only）：Real 軸五頁 × 缺漏／過期／失敗／冷啟動／部分失敗 的**現況**驗收釘。

只驗「現況已是正確行為」：missing≠0、不外洩數值、不假裝帳戶／持有、單一事實失敗不拖垮另一事實、位階無資料日 ⇒ 不出現過期。
⛔ 不改 src／shared／既有測試／文案；字樣一律引用既有常數（`shared.ui2_contract.text`）。
R7 §4（docs/vnext/NEWUI2_CURRENT_TARGET_R7_2026-12-07.md:50）的 L0–L4「等級」本身尚無實作（BACKLOG R7-DEGRADE-L1L2-POPULATION，
待 Decision Gate），本檔**不**驗等級，只驗等級之下既有的 Data State 行為。
"""
from __future__ import annotations

import pytest

from shared.ui2_contract import text as T
from shared.ui2_contract.models import FieldState
from shared.ui2_contract.pages import P4_DATA, P4_HOLD, P4_ME, P4_MARKET, P4_TARGET, PAGE_IDS
from src.services.ui2 import real_canonical as RC, real_feed as RF
from src.services.ui2.real_canonical import REGIME_LABEL
from tests.test_ui2_guards import _all_fields
from tests.test_ui2_real_feed import (
    _REGIME_COMBOS, _TWII_COMBOS, _boom_shell, _feed, _regime, _regime_triplet, _twii_field, _twii_view, _vms,
    check_only_wired_fields_carry_data,
)
from tests.test_ui2_safe_degrade_regression_1202 import _real_at, _visible_text

_SECRET = "secret-token"
# 「確證空組合」語意字樣：降級／冷啟下不得出現（現況＝不存在這類字樣；持有／我的頁恆為「尚未開放」固定列）
_EMPTY_CLAIMS = ("沒有持股", "尚無持股", "無持股", "0 檔", "持股 0", "空清單", "目前沒有", "已確認為空")
_REGIME_VALUES = tuple(REGIME_LABEL.values())


def _blob_has_no_leak(blob: str) -> None:
    assert _SECRET not in blob and "Traceback" not in blob
    for bad in _EMPTY_CLAIMS:
        assert bad not in blob, f"降級／冷啟不得出現確證空字樣 {bad!r}"
    assert "已登入" not in blob, "不得假裝帳戶狀態"
    for v in _REGIME_VALUES:
        assert f">{v}<" not in blob, f"位階標籤 {v!r} 不得在無位階事實時出現"


# ══════════════════════════════════════════════════════════════════
# ① 整體讀取失敗（降級殼）× 五頁（渲染層）：不拋、不外洩、不假裝空／零
# ══════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("page", PAGE_IDS)
def test_x1_degraded_shell_every_page_shows_notice_and_no_values(monkeypatch, page):
    _boom_shell(monkeypatch, lambda: RuntimeError(_SECRET))
    at = _real_at(page)
    assert not at.exception
    blob = _visible_text(at)
    assert T.REAL_FEED_DEGRADED_TEXT in blob
    _blob_has_no_leak(blob)
    if page == P4_HOLD:
        assert RC._R_PATH_C in blob                    # 持有頁恆為「尚未開放」固定列，不因降級變成空／0
    if page == P4_ME:
        assert RC._R_ME in blob                        # 我的頁不假裝帳戶狀態


@pytest.mark.parametrize("page", [P4_HOLD, P4_ME])
def test_x1b_hold_and_me_do_not_depend_on_the_snapshot(monkeypatch, page):
    """預設路徑（`get_real_page_vm`；未設定個人持股 panel）：持有／我的的 VM 不吃 snapshot，任何事實組合（含全失敗）下恆相同
    （沒有可降級的資料，也就沒有可偽造的空／零）。⛔ 不含 `get_holdings_page_vm`（panel 已設定時才走；不在本片範圍）。"""
    base = _vms(_feed(monkeypatch))[page]
    for tw in _TWII_COMBOS.values():
        for rg in _REGIME_COMBOS.values():
            try:
                other = _vms(_feed(monkeypatch, **tw, **rg))[page]
            except Exception:                           # 契約違反組合在別處已有 loud 測試；此處只比可建構者
                continue
            assert other == base


# ══════════════════════════════════════════════════════════════════
# ② 單一事實失敗／缺漏／過期 × 另一事實（部分失敗）：互相隔離
# ══════════════════════════════════════════════════════════════════
_BASE_TW = _TWII_COMBOS["ok"]
_BASE_RG = _REGIME_COMBOS["unloaded"]
_VALID_TW = [k for k in _TWII_COMBOS if k not in ("contract",)]
_VALID_RG = [k for k in _REGIME_COMBOS if k not in ("contract",)]


@pytest.mark.parametrize("tw", _VALID_TW)
@pytest.mark.parametrize("rg", _VALID_RG)
def test_x2_one_fact_never_changes_the_other(monkeypatch, tw, rg):
    """台股事實只決定台股欄、位階事實只決定位階欄（📊🎯 位階三處、🗂 兩列的狀態）：換掉另一個事實，本欄不變。"""
    snap = _feed(monkeypatch, **_TWII_COMBOS[tw], **_REGIME_COMBOS[rg])
    twii_only = _feed(monkeypatch, **_TWII_COMBOS[tw], **_BASE_RG)
    regime_only = _feed(monkeypatch, **_BASE_TW, **_REGIME_COMBOS[rg])
    assert _twii_field(snap) == _twii_field(twii_only)
    assert _regime_triplet(_vms(snap)) == _regime_triplet(_vms(regime_only))
    st, st_t, st_r = RC.freshness_states(snap), RC.freshness_states(twii_only), RC.freshness_states(regime_only)
    assert st["twii"] == st_t["twii"] and st["regime"] == st_r["regime"]


@pytest.mark.parametrize("page", PAGE_IDS)
@pytest.mark.parametrize("which", ["twii_failed", "regime_failed"])
def test_x2b_single_fact_exception_every_page_renders_without_page_notice(monkeypatch, page, which):
    """只有一個事實拋例外（另一個正常）× 五頁渲染：不拋、不外洩例外字串、不出現整頁降級提示（那是整體失敗專用）。"""
    kw = dict(twii_exc=RuntimeError(_SECRET)) if which == "twii_failed" else dict(regime_exc=RuntimeError(_SECRET))
    snap = _feed(monkeypatch, **kw)
    at = _real_at(page)
    assert not at.exception
    blob = _visible_text(at)
    assert _SECRET not in blob and T.REAL_FEED_DEGRADED_TEXT not in blob
    if which == "regime_failed" and page in (P4_MARKET, P4_TARGET):
        assert "市場位階暫時無法讀取" in blob                      # 位階失敗：固定人話句
        assert _twii_field(snap).state is not FieldState.UNAVAILABLE    # 台股事實不被拖成失敗
    if which == "twii_failed" and page == P4_MARKET:
        assert "台股加權指數暫時無法讀取" in blob
        _, t, d = _regime_triplet(_vms(snap))
        assert t.state is FieldState.NOT_EVALUATED and d.state is FieldState.NOT_EVALUATED   # 位階（未載入）不被拖成失敗


# ══════════════════════════════════════════════════════════════════
# ③ 冷啟動（無任何快取檔）× 五頁
# ══════════════════════════════════════════════════════════════════
def test_x3_cold_start_vm_every_page_has_no_values(tmp_path, monkeypatch):
    """空 cwd（無台股 parquet、無 macro_state.json）→ 台股 Missing、位階未載入；任一未接線欄不帶資料；五頁 VM 皆可建構。"""
    monkeypatch.chdir(tmp_path)
    snap = RF.read_real_snapshot()
    vms = _vms(snap)
    assert check_only_wired_fields_carry_data(vms) == []
    tw = _twii_field(snap)
    assert tw.state is FieldState.MISSING and tw.value_text is None and tw.freshness.as_of is None
    for f in _regime_triplet(vms):
        assert f.state is FieldState.NOT_EVALUATED and f.value_text is None
    for vm in vms.values():
        for f in _all_fields(vm):
            assert f.value_text not in ("0", "0.0", "0.00"), f"冷啟動不得出現補零值：{f.label}"


@pytest.mark.parametrize("page", PAGE_IDS)
def test_x3b_cold_start_every_page_renders_clean(tmp_path, monkeypatch, page):
    monkeypatch.chdir(tmp_path)
    at = _real_at(page)
    assert not at.exception
    blob = _visible_text(at)
    assert T.REAL_FEED_DEGRADED_TEXT not in blob              # 冷啟不是整體讀取失敗
    _blob_has_no_leak(blob)
    if page == P4_DATA:
        assert T.TEXT_MISSING_NOT_READY in blob or T.TEXT_NOT_LOADED in blob


# ══════════════════════════════════════════════════════════════════
# ④ 位階無資料日（regime_spec.as_of 恆 None）⇒ 任何組合都不得出現「過期」
# ══════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("rg", _VALID_RG)
def test_x4_regime_never_shows_stale(monkeypatch, rg):
    snap = _feed(monkeypatch, **_BASE_TW, **_REGIME_COMBOS[rg])
    vms = _vms(snap)
    for f in _regime_triplet(vms):
        assert f.state is not FieldState.STALE and f.freshness.as_of is None
        assert T.TEXT_STALE_UNKNOWN not in (f.status_text or "") + (f.detail or "")
        assert "過期" not in (f.status_text or "") + (f.detail or "")
    assert RC.freshness_states(snap)["regime"] != "stale"
    rows = [s for s in RC.freshness_item_specs(snap) if s.get("key") == "item_regime"]
    assert len(rows) == 1 and rows[0].get("state") != "stale" and rows[0].get("as_of") is None
