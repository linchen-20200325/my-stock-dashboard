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


@pytest.mark.parametrize("a,b", [(S.SUCCESS, S.SUCCESS), (S.NOT_CHECKED, S.NOT_CHECKED), (S.SUCCESS, S.NOT_CHECKED)])
def test_normal_nas_rows_collapse_and_go_last(on, a, b):
    h = V._block_html(_rep(a, b))
    assert "<details" in h and "open" not in h.split("<details", 1)[1].split(">", 1)[0]
    # 外部三源＋資料發布狀態在 <details> 之前（首屏）；NAS 兩列只在 <details> 內
    pre, post = h.split("<details", 1)
    for lb in (D.TEXT_DIAG_LABEL_FINMIND, D.TEXT_DIAG_LABEL_YAHOO, D.TEXT_DIAG_LABEL_TWSE, D.TEXT_DIAG_LABEL_PUBLICATION):
        assert lb in pre
    assert D.TEXT_DIAG_LABEL_NAS_RELAY in post and D.TEXT_DIAG_LABEL_NAS_RELAY not in pre
    assert D.TEXT_DIAG_NOTE in pre            # 防誤信說明留首屏


@pytest.mark.parametrize("bad", [S.FAILED, S.AUTH_UNVERIFIED, S.NOT_CONFIGURED])
@pytest.mark.parametrize("which", ["relay", "proxy"])
def test_abnormal_nas_auto_escalates_to_first_screen(on, bad, which):
    kw = {"nas_relay": S.SUCCESS, "nas_proxy": S.SUCCESS}
    kw["nas_" + which] = bad
    h = V._block_html(_rep(**kw))
    assert "<details" not in h
    assert h.index(D.TEXT_DIAG_LABEL_NAS_RELAY) < h.index(D.TEXT_DIAG_LABEL_EXTERNAL)


def test_external_rows_never_inside_details_and_failed_stays_danger(on):
    h = V._block_html(_rep(S.SUCCESS, S.SUCCESS, ext=S.FAILED, reason=D.DiagReason.TIMEOUT))
    post = h.split("<details", 1)[1]
    for lb in (D.TEXT_DIAG_LABEL_FINMIND, D.TEXT_DIAG_LABEL_YAHOO, D.TEXT_DIAG_LABEL_TWSE):
        assert lb not in post
    assert S.FAILED.value in h


def test_reasons_slot_is_outside_block_and_unchanged(on):
    rep = _rep(S.SUCCESS, S.SUCCESS, ext=S.FAILED, reason=D.DiagReason.TIMEOUT)
    r = V._reasons(rep)
    assert D.DiagReason.TIMEOUT.value in r and "<details" not in r and "<details" not in V._block_html(rep).split("</details>")[-1]
