"""Q29(b) 連線診斷分級草稿（G1 A／B／C）：預設關＝與先前逐位元組相同；開啟後只收合「正常」NAS 兩列，異常自動升首屏。"""
from __future__ import annotations

import itertools

import pytest

from shared.ui2_contract import diag as D
from src.ui2.views import data as V

S = D.DiagStatus
_PR = D.ProbeResult


def _rep(nas_relay=S.NOT_CHECKED, nas_proxy=S.NOT_CHECKED, ext=S.NOT_CHECKED, reason=D.DiagReason.NONE):
    return D.DiagReport(_PR(nas_relay), _PR(nas_proxy), _PR(ext, reason), _PR(ext), _PR(ext))


def test_default_off_and_html_identical_to_untiered():
    assert V.DIAG_TIERING_DRAFT is False
    for a, b in itertools.product(S, S):
        h = V._block_html(_rep(a, b))
        assert "<details" not in h and h.index("NAS 中繼站") < h.index("外部資料連線")


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setattr(V, "DIAG_TIERING_DRAFT", True)


@pytest.mark.parametrize("a,b", [(S.SUCCESS, S.SUCCESS)])
def test_normal_nas_rows_leave_first_screen_block_and_go_to_tech_tier(on, a, b):
    rep = _rep(a, b)
    h = V._block_html(rep)
    # 第一層區塊：外部三源＋資料發布狀態＋防誤信說明；NAS 兩列與 <details> 都不在內
    assert "<details" not in h and D.TEXT_DIAG_LABEL_NAS_RELAY not in h and D.TEXT_DIAG_LABEL_NAS_PROXY not in h
    for lb in (D.TEXT_DIAG_LABEL_FINMIND, D.TEXT_DIAG_LABEL_YAHOO, D.TEXT_DIAG_LABEL_TWSE, D.TEXT_DIAG_LABEL_PUBLICATION):
        assert lb in h
    assert D.TEXT_DIAG_NOTE in h and h.endswith("</div>")
    # 第三層：預設收合（無 open）、含 NAS 兩列
    t = V.tech_html(rep)
    assert "<details" in t and "open" not in t.split("<details", 1)[1].split(">", 1)[0]
    assert D.TEXT_DIAG_LABEL_NAS_RELAY in t and D.TEXT_DIAG_LABEL_NAS_PROXY in t and D.TEXT_DIAG_TECH_SUMMARY_DRAFT in t
    for lb in (D.TEXT_DIAG_LABEL_FINMIND, D.TEXT_DIAG_LABEL_YAHOO, D.TEXT_DIAG_LABEL_TWSE):
        assert lb not in t


@pytest.mark.parametrize("bad", [S.FAILED, S.AUTH_UNVERIFIED, S.NOT_CONFIGURED, S.NOT_CHECKED])
@pytest.mark.parametrize("which", ["relay", "proxy"])
def test_abnormal_nas_auto_escalates_to_first_screen(on, bad, which):
    kw = {"nas_relay": S.SUCCESS, "nas_proxy": S.SUCCESS}
    kw["nas_" + which] = bad
    rep = _rep(**kw)
    assert V.tech_html(rep) == "" and not V.tech_deferred(rep)
    h = V._block_html(rep)
    assert "<details" not in h
    assert h.index(D.TEXT_DIAG_LABEL_NAS_RELAY) < h.index(D.TEXT_DIAG_LABEL_EXTERNAL)


def test_external_rows_never_inside_details_and_failed_stays_danger(on):
    h = V._block_html(_rep(S.SUCCESS, S.SUCCESS, ext=S.FAILED, reason=D.DiagReason.TIMEOUT))
    t = V.tech_html(_rep(S.SUCCESS, S.SUCCESS, ext=S.FAILED, reason=D.DiagReason.TIMEOUT))
    for lb in (D.TEXT_DIAG_LABEL_FINMIND, D.TEXT_DIAG_LABEL_YAHOO, D.TEXT_DIAG_LABEL_TWSE):
        assert lb not in t and lb in h
    assert S.FAILED.value in h


def test_reasons_slot_is_outside_block_and_unchanged(on):
    rep = _rep(S.SUCCESS, S.SUCCESS, ext=S.FAILED, reason=D.DiagReason.TIMEOUT)
    r = V._reasons(rep)
    assert D.DiagReason.TIMEOUT.value in r and "<details" not in r and "<details" not in V._block_html(rep).split("</details>")[-1]


@pytest.mark.parametrize("st", list(S))
@pytest.mark.parametrize("which", ["relay", "proxy"])
def test_only_success_collapses_five_states(on, st, which):
    """五態：僅「連線成功」兩列都成功才收合；其餘（含尚未檢查）留首屏。"""
    kw = {"nas_relay": S.SUCCESS, "nas_proxy": S.SUCCESS}
    kw["nas_" + which] = st
    rep = _rep(**kw)
    assert V.tech_deferred(rep) == (st == S.SUCCESS)
    assert ("<details" in V.tech_html(rep)) == (st == S.SUCCESS)
    assert "<details" not in V._block_html(rep)


def test_summary_css_inline_only_when_collapsed_and_global_css_untouched(on):
    from src.ui2.shell import css
    assert ".ui2-diag__tech" not in css.CSS            # 旗標關：全域 CSS 不含（golden 不動）
    assert "summary:focus-visible" in D.DIAG_TECH_CSS
    assert D.DIAG_TECH_CSS in V.tech_html(_rep(S.SUCCESS, S.SUCCESS))
    assert D.DIAG_TECH_CSS not in V._block_html(_rep(S.SUCCESS, S.SUCCESS))
    assert D.DIAG_TECH_CSS not in V.tech_html(_rep(S.FAILED, S.SUCCESS))


# ── 置末（R7 §2/3 第三層）：render() 呼叫順序 ──────────────────────────────────────────────
def _order(monkeypatch, rep, flag):
    calls: list[str] = []
    monkeypatch.setattr(V, "DIAG_TIERING_DRAFT", flag)
    monkeypatch.setattr(V, "render_title", lambda vm: calls.append("title"))
    monkeypatch.setattr(V, "first_screen_html", lambda fs: "FS")
    monkeypatch.setattr(V, "render_diag", lambda dc=None: (calls.append("diag"), rep)[1])
    monkeypatch.setattr(V, "render_cards", lambda vm: calls.append("cards"))
    monkeypatch.setattr(V, "render_sections", lambda vm, **k: calls.append("sections"))
    monkeypatch.setattr(V, "render_items", lambda vm: calls.append("items"))
    monkeypatch.setattr(V, "_md", lambda h: calls.append("TECH" if "ui2-diag__tech" in h else "md"))

    class _VM:  # render() 只讀 vm.context.first_screen
        context = type("C", (), {"first_screen": None})()

    V.render(_VM())
    return calls


def test_render_order_flag_on_tech_is_last(monkeypatch):
    c = _order(monkeypatch, _rep(S.SUCCESS, S.SUCCESS), True)
    assert c == ["title", "md", "diag", "cards", "sections", "items", "TECH"]


@pytest.mark.parametrize("flag,rep", [(False, _rep(S.SUCCESS, S.SUCCESS)), (True, _rep(S.FAILED, S.SUCCESS)),
                                      (True, _rep(S.SUCCESS, S.NOT_CHECKED))])
def test_render_order_no_tech_tier_when_off_or_abnormal(monkeypatch, flag, rep):
    c = _order(monkeypatch, rep, flag)
    assert c == ["title", "md", "diag", "cards", "sections", "items"]     # 旗標關／異常：無末位節點，異常仍在首屏區塊內


# ── O1 S1（#1691 c7613490044）：真 render_diag＋旗標開 → 回傳 DiagReport，且 tier-3 在頁末 ──────────────────
def _real_diag_order(monkeypatch, rep):
    calls: list[str] = []
    monkeypatch.setattr(V, "DIAG_TIERING_DRAFT", True)
    monkeypatch.setattr(V.st, "session_state", {V.KEY_DIAG_REPORT: rep})       # 真 `_current_report()` 讀這份
    monkeypatch.setattr(V.st, "empty", lambda: type("Slot", (), {"markdown": lambda self, h, **k: calls.append("slot")})())
    monkeypatch.setattr(V.st, "button", lambda *a, **k: False)
    monkeypatch.setattr(V, "render_title", lambda vm: calls.append("title"))
    monkeypatch.setattr(V, "first_screen_html", lambda fs: "FS")
    monkeypatch.setattr(V, "render_cards", lambda vm: calls.append("cards"))
    monkeypatch.setattr(V, "render_sections", lambda vm, **k: calls.append("sections"))
    monkeypatch.setattr(V, "render_items", lambda vm: calls.append("items"))
    monkeypatch.setattr(V, "_md", lambda h: calls.append("TECH" if "ui2-diag__tech" in h else "md"))

    class _VM:
        context = type("C", (), {"first_screen": None})()

    V.render(_VM())          # 真 render_diag（⛔ 不 mock）
    return calls


def test_real_render_diag_returns_diag_report_and_tech_tier_is_last(monkeypatch):
    rep = _rep(S.SUCCESS, S.SUCCESS)
    monkeypatch.setattr(V.st, "session_state", {V.KEY_DIAG_REPORT: rep})
    monkeypatch.setattr(V.st, "empty", lambda: type("Slot", (), {"markdown": lambda self, h, **k: None})())
    monkeypatch.setattr(V.st, "button", lambda *a, **k: False)
    got = V.render_diag(None)
    assert isinstance(got, D.DiagReport) and got == rep                       # 突變「render_diag 回傳 None」→ 此處紅
    c = _real_diag_order(monkeypatch, rep)
    assert c[-1] == "TECH" and c.count("TECH") == 1                           # NAS 收合節點在頁末（items 之後）
    assert c.index("items") < c.index("TECH")


def test_real_render_diag_abnormal_has_no_tech_node(monkeypatch):
    c = _real_diag_order(monkeypatch, _rep(S.FAILED, S.SUCCESS))
    assert "TECH" not in c and c[-1] == "items"
