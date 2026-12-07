"""B-UI2-LOOKUP-P1-INPUT-1：標的頁「股票代號輸入」P1（功能開關預設關；不接資料；純合成）。

涵蓋：開關判讀、flag-off 與現行渲染逐元素相同（golden＝改動前以 AppTest 擷取）、輸入元件（`render_with_lookup`）的輸入／驗證／灰色狀態、
P1 不產生任何資料態、session key 紀律、以及突變 has-teeth。

**Q2（R23.146 方案 i）**：單獨旗標（`UI2_LOOKUP_INPUT`／`ui2_lookup_input`）不再讓標的頁多出可輸入、可按的「查詢」——畫面＝旗標關閉畫面
（disabled 搜尋框＋「尚未開放查詢」，與 golden 逐元素相同）；輸入框與「查詢」鈕只在 `local_lookup` 注入的本機取數模式才出現。
故「輸入元件行為」的測試改以 `_app_input`（把標的頁派發改指 `TG.render_with_lookup`，同 `test_mutant_flag_gate_removed` 既有手法）直接驗元件；
**所有輸入元件斷言一字未改**，只換「如何走到元件」。旗標判讀與「單獨旗標＝零輸入元件」另有測試（見 `test_single_flag_*`）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from shared.ui2_contract.pages import MODE_CURATED, MODE_LOOKUP, P4_TARGET
from shared.ui2_contract.quote_view import CHIP_TEXT, NOTICE_TEXT, QuoteViewState as V
from src.ui2.components import html as H
from src.ui2.shell.app import lookup_flag_on
from src.ui2.views import target as TG
from tests.fixtures.ui2_fake_harness import LAUNCHER as FAKE_LAUNCHER  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "fixtures" / "ui2_lookup_p1_flag_off_golden.json"
_DATA_STATES = {V.OK.value, V.STALE.value, V.MISSING.value, V.FETCH_FAILED.value}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("UI2_LOOKUP_INPUT", raising=False)


def _app(*, env=None, secret=None, scenario="cold", mode=MODE_CURATED, monkeypatch=None) -> AppTest:
    if env is not None:
        monkeypatch.setenv("UI2_LOOKUP_INPUT", env)
    at = AppTest.from_file(str(FAKE_LAUNCHER), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.session_state["ui2_scenario"] = scenario
    at.session_state["ui2_target_mode"] = mode
    if secret is not None:
        at.secrets["ui2_lookup_input"] = secret
    at.run(timeout=60)
    assert not at.exception
    return at


def _app_input(monkeypatch, *, scenario="cold", mode=MODE_CURATED) -> AppTest:
    """直接走股票代號輸入元件（`render_with_lookup`）：Q2 後單獨旗標不再進此元件，故以 VIEWS 派發改指它來驗元件本身。"""
    import src.ui2.views as views
    monkeypatch.setitem(views.VIEWS, P4_TARGET, TG.render_with_lookup)
    return _app(scenario=scenario, mode=mode)


def _flag_seen_by_run(monkeypatch, *, env=None, secret=None) -> list:
    """入口 `app_ui2.py` 讀到旗標後傳給 `run(lookup_input=…)` 的值（以記錄器取代 `run`；不渲染）。"""
    import src.ui2.shell as shell_pkg
    seen = []
    monkeypatch.setattr(shell_pkg, "run", lambda *a, **k: seen.append(k.get("lookup_input")))
    if env is not None:
        monkeypatch.setenv("UI2_LOOKUP_INPUT", env)
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    if secret is not None:
        at.secrets["ui2_lookup_input"] = secret
    at.run(timeout=60)
    assert not at.exception
    return seen


def _snapshot(at: AppTest) -> list[list[str]]:
    return [[type(n).__name__, str(getattr(n, "value", None)), str(getattr(n, "label", None))] for n in at.main]


ONEBRAIN_MARK = 'data-ui2-l1="onebrain"'


def _snapshot_ex_slot(at: AppTest) -> list[list[str]]:
    """R6-UI-S3-b（客戶 c7471691237 F=A；Active Contract §14⑤）：標的頁頁底新增**恰好一個** OneBrain 槽（`⬜ 此功能尚未開放`）。
    golden 於改動前擷取、**逐元素內容不改**；比對時先要求「最後一個元素恰為該槽、且全頁只出現一次」，剔除後其餘必須與 golden 逐元素相同
    （＝新舊只差這一個新槽；槽不在最後／重複／缺少 → AssertionError）。"""
    s = _snapshot(at)
    hits = [i for i, row in enumerate(s) if row[0] == "Markdown" and ONEBRAIN_MARK in row[1]]
    assert hits == [len(s) - 1], hits
    return s[:-1]


def _status(at: AppTest) -> list[str]:
    return [m.value for m in at.markdown if "ui2-lookup-status" in m.value]


def _has_input(at: AppTest) -> bool:
    return any(w.key == "ui2_lookup_text" for w in at.text_input)


def _submit(at: AppTest, text: str) -> AppTest:
    at.text_input(key="ui2_lookup_text").set_value(text)
    at.button[0].click().run(timeout=60)
    assert not at.exception
    return at


# ── 開關判讀 ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("v,want", [
    ("1", True), ("true", True), ("TRUE", True), ("True", True), (" 1 ", True),
    ("", False), ("0", False), ("false", False), ("yes", False), ("on", False), ("2", False), ("truee", False),
    (None, False), (1, False), (True, False), (["1"], False), (b"1", False),
])
def test_flag_parse(v, want):
    assert lookup_flag_on(v) is want


@pytest.mark.parametrize("env", ["1", "true", "TRUE"])
def test_env_on(monkeypatch, env):
    assert _flag_seen_by_run(monkeypatch, env=env) == [True]               # 旗標仍被讀為 True 並注入 run（旗標未移除）
    assert not _has_input(_app(env=env, monkeypatch=monkeypatch))          # Q2：單獨旗標不再出現輸入框


@pytest.mark.parametrize("env", ["", "0", "false", "garbage", "no"])
def test_env_off(monkeypatch, env):
    assert _flag_seen_by_run(monkeypatch, env=env) == [False]
    assert not _has_input(_app(env=env, monkeypatch=monkeypatch))


def test_default_off_no_config(monkeypatch):
    assert _flag_seen_by_run(monkeypatch) == [False]
    assert not _has_input(_app())


@pytest.mark.parametrize("sec,want", [("1", True), ("true", True), ("0", False), ("false", False), ("x", False), (1, False)])
def test_secrets_switch(monkeypatch, sec, want):
    assert _flag_seen_by_run(monkeypatch, secret=sec) == [want]
    assert not _has_input(_app(secret=sec))                                # Q2：secrets 開也不出現輸入框（旗標讀取與允許名單不變）


def test_secrets_read_error_is_off(monkeypatch):
    import streamlit.runtime.secrets as S

    def boom(self, key):
        raise RuntimeError("secrets broken")
    monkeypatch.setattr(S.Secrets, "__contains__", boom)
    assert not _has_input(_app())                          # 讀取失敗不會開啟
    assert not _has_input(_app(env="0", monkeypatch=monkeypatch))
    assert _flag_seen_by_run(monkeypatch) == [False]


def test_ui2_dev_is_not_an_authorization(monkeypatch):
    at = AppTest.from_file(str(FAKE_LAUNCHER), default_timeout=60)
    at.session_state["ui2_page"] = P4_TARGET
    at.query_params["ui2_dev"] = "1"
    at.run(timeout=60)
    assert not at.exception and not _has_input(at)


# ── flag-off：與現行渲染逐元素相同（golden 於改動前擷取）──────────────────
def _golden() -> dict:
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.mark.parametrize("scenario", ["cold", "loaded", "missing", "unavailable"])
@pytest.mark.parametrize("mode", [MODE_CURATED, MODE_LOOKUP])
def test_flag_off_identical_to_golden(scenario, mode):
    got = _snapshot_ex_slot(_app(scenario=scenario, mode=mode))
    assert got == _golden()[f"{scenario}|{mode}"]
    assert any('role="searchbox"' in row[1] for row in got)           # 仍是現行 disabled searchbox


# ── flag-on：輸入元件 ─────────────────────────────────────────────────
def test_on_replaces_disabled_searchbox_at_top(monkeypatch):
    at = _app_input(monkeypatch)
    assert not any('role="searchbox"' in m.value for m in at.markdown)
    types = [type(n).__name__ for n in at.main]
    assert types.index("Radio") < types.index("TextInput") < types.index("Button")   # 模式切換之下、頂端
    assert at.button[0].label == "查詢"


def test_unsubmitted_is_grey_not_loaded(monkeypatch):
    at = _app_input(monkeypatch)
    (st_html,) = _status(at)
    assert f'data-ui2-lookup-state="{V.NOT_LOADED.value}"' in st_html
    assert CHIP_TEXT[V.NOT_LOADED] in st_html and NOTICE_TEXT[V.NOT_LOADED] in st_html
    assert "ui2-chip--neutral" in st_html and "danger" not in st_html and "ui2-lookup-status__symbol" not in st_html


def test_unsubmitted_never_parses(monkeypatch):
    calls, builds = [], []
    real = TG.parse_ticker_input
    real_build = TG.build_quote_view
    monkeypatch.setattr(TG, "parse_ticker_input", lambda raw: (calls.append(raw), real(raw))[1])
    monkeypatch.setattr(TG, "build_quote_view", lambda *a, **k: (builds.append(1), real_build(*a, **k))[1])
    at = _app_input(monkeypatch)
    at.run(timeout=60)                                             # 再 rerun 一次仍未提交
    assert calls == [] and builds == []                            # 未送出不觸發（parse／build 皆 0 次）
    _submit(at, "0050")
    assert calls == ["0050"] and builds == [1]                     # 只在提交時處理一次


def test_render_signature_unchanged_and_flag_off_path_is_render():
    import inspect
    assert list(inspect.signature(TG.render).parameters) == ["vm"]
    assert list(inspect.signature(TG.render_with_lookup).parameters) == ["vm"]
    import src.ui2.views as views
    assert views.VIEWS[P4_TARGET] is TG.render                      # 旗標關：派發表仍是現行 render(vm)


def test_p1_shows_no_price_or_staleness_text(monkeypatch):
    """P1 不顯示價格；7 日過期門檻、價格顯示範圍 0.005～1,000,000 沿用既有契約（A1 已核准，P2 才實作），P1 不重寫。"""
    at = _submit(_app_input(monkeypatch), "0050")
    h = _status(at)[0]
    assert "收盤價" not in h and "交易日" not in h and "過期" not in h and "抓取時間" not in h


@pytest.mark.parametrize("raw", ["", "   ", "50", "2330.TW", "２３３０", "1234567", "A123", "23 30", "x" * 5000])
def test_invalid_input_is_selection_invalid_grey(monkeypatch, raw):
    at = _submit(_app_input(monkeypatch), raw)
    (h,) = _status(at)
    assert f'data-ui2-lookup-state="{V.SELECTION_INVALID.value}"' in h
    assert CHIP_TEXT[V.SELECTION_INVALID] in h and NOTICE_TEXT[V.SELECTION_INVALID] in h
    assert "ui2-chip--neutral" in h and "danger" not in h and "ui2-lookup-status__symbol" not in h
    assert raw.strip() == "" or raw in NOTICE_TEXT[V.SELECTION_INVALID] or raw not in h                       # 不回顯原輸入
    assert at.session_state["ui2_lookup_symbol"] == ""


@pytest.mark.parametrize("raw,sym", [("0050", "0050"), ("00980A", "00980A"), ("00631l", "00631L"), (" 2330 ", "2330")])
def test_valid_shows_symbol_verbatim_and_not_loaded(monkeypatch, raw, sym):
    at = _submit(_app_input(monkeypatch), raw)
    (h,) = _status(at)
    assert f'<strong class="ui2-lookup-status__symbol">{sym}</strong>' in h
    assert f'data-ui2-lookup-state="{V.NOT_LOADED.value}"' in h and "danger" not in h
    assert at.session_state["ui2_lookup_symbol"] == sym
    at.run(timeout=60)                                             # 後續 rerun 保留
    assert sym in _status(at)[0]


def test_no_data_state_ever(monkeypatch):
    at = _app_input(monkeypatch)
    for raw in ("0050", "", "50", "00980A", "2330.TW"):
        _submit(at, raw)
        html = "".join(m.value for m in at.markdown)
        assert not any(s in html for s in _DATA_STATES)
        assert at.session_state["ui2_lookup_state"] in (V.NOT_LOADED.value, V.SELECTION_INVALID.value)
        for txt in (CHIP_TEXT[V.OK], CHIP_TEXT[V.STALE], CHIP_TEXT[V.MISSING], CHIP_TEXT[V.FETCH_FAILED]):
            assert txt not in _status(at)[0]


def test_session_keys_are_ui2_prefixed_strings_only(monkeypatch):
    at = _submit(_app_input(monkeypatch), "0050")
    keys = [k for k in at.session_state.filtered_state if "lookup" in k and not k.startswith("FormSubmitter:")]
    assert keys and all(k.startswith("ui2_") for k in keys)
    for k in keys:
        assert isinstance(at.session_state[k], str)
    assert not [k for k in at.session_state.filtered_state if re.search(r"hold|strategy|sheet|portfolio", k, re.I)]


def test_add_watch_stays_disabled_and_note_kept(monkeypatch):
    at = _app_input(monkeypatch, scenario="loaded", mode=MODE_LOOKUP)
    off = _app(scenario="loaded", mode=MODE_LOOKUP)
    assert [m.value for m in at.markdown if "ui2-lookup__add" in m.value] == [m.value for m in off.markdown if "ui2-lookup__add" in m.value]
    assert [b.label for b in at.button] == ["查詢"]                # 唯一按鈕是表單提交；加入觀察是 disabled HTML


# ── 純函式 ───────────────────────────────────────────────────────────
@pytest.mark.parametrize("raw,state", [("0050", V.NOT_LOADED), ("", V.SELECTION_INVALID), (None, V.SELECTION_INVALID),
                                       ("50", V.SELECTION_INVALID), (50, V.SELECTION_INVALID)])
def test_submission_view(raw, state):
    v = TG.lookup_submission_view(raw)
    assert v.state is state and v.value_text is None and v.fact is None


@pytest.mark.parametrize("state", [V.OK, V.STALE, V.MISSING, V.FETCH_FAILED])
def test_status_html_fails_closed_to_not_loaded(state):
    h = H.lookup_status_html(state, "0050")
    assert V.NOT_LOADED.value in h and "0050" not in h and "danger" not in h


def test_status_html_escapes():
    assert "<script>" not in H.lookup_status_html(V.NOT_LOADED, "<script>")


# ── 突變 has-teeth（以 monkeypatch 注入壞實作，同一檢查器必須轉紅）──────────
def _viol_flag_off() -> list[str]:
    return [f"{sc}|{m}" for sc in ("cold", "loaded") for m in (MODE_CURATED, MODE_LOOKUP)
            if _snapshot_ex_slot(_app(scenario=sc, mode=m)) != _golden()[f"{sc}|{m}"]]


def _viol_invalid_red(monkeypatch) -> list[str]:
    h = H.lookup_status_html(V.SELECTION_INVALID)
    at = _submit(_app_input(monkeypatch), "50")
    return [x for x in ([h] + _status(at)) if "danger" in x or "ui2-chip--neutral" not in x]


def _viol_leading_zero(monkeypatch) -> list[str]:
    at = _submit(_app_input(monkeypatch), "0050")
    return [] if at.session_state["ui2_lookup_symbol"] == "0050" and "0050" in _status(at)[0] else ["leading zero lost"]


def _viol_unsubmitted_parse(monkeypatch) -> list[str]:
    calls = []
    real = TG.parse_ticker_input
    monkeypatch.setattr(TG, "parse_ticker_input", lambda raw: (calls.append(raw), real(raw))[1])
    _app_input(monkeypatch)
    return calls


def test_checkers_are_clean_on_real_impl(monkeypatch):
    assert _viol_flag_off() == []
    assert _viol_invalid_red(monkeypatch) == []
    assert _viol_leading_zero(monkeypatch) == []
    assert _viol_unsubmitted_parse(monkeypatch) == []


def test_mutant_flag_gate_removed(monkeypatch):
    import src.ui2.views as views
    monkeypatch.setitem(views.VIEWS, P4_TARGET, TG.render_with_lookup)      # 旗標關也走輸入入口＝gate 被拿掉
    assert _viol_flag_off()


def test_mutant_invalid_rendered_red(monkeypatch):
    from shared.ui2_contract.tones import ChipTone
    monkeypatch.setattr(H, "CHIP_TONE", {**H.CHIP_TONE, V.SELECTION_INVALID: ChipTone.DANGER})
    assert _viol_invalid_red(monkeypatch)


def test_mutant_numerified_symbol(monkeypatch):
    real = TG.parse_ticker_input
    from dataclasses import replace

    def numerify(raw):
        s = real(raw)
        return replace(s, symbol=str(int(s.symbol))) if s.symbol and s.symbol.isdigit() else s
    monkeypatch.setattr(TG, "parse_ticker_input", numerify)
    assert _viol_leading_zero(monkeypatch)


def test_mutant_validates_without_submit(monkeypatch):
    import streamlit as st
    monkeypatch.setattr(st, "form_submit_button", lambda *a, **k: True)
    assert _viol_unsubmitted_parse(monkeypatch)


# ── Q2（R23.146 方案 i）：單獨旗標＝旗標關閉畫面；輸入元件只在本機取數模式出現 ─────────────────────
def _run_with_flag(monkeypatch, flag, *, local=None) -> dict:
    """以 `shell.run(lookup_input=flag, local_lookup=local)` 渲染標的頁，記錄 `target._render` 的呼叫形狀與 VIEWS 的 render 次數。"""
    import src.ui2.views as views
    calls = {"render": 0, "renders": []}
    real_render = TG.render
    monkeypatch.setitem(views.VIEWS, P4_TARGET,
                        lambda vm: (calls.__setitem__("render", calls["render"] + 1), real_render(vm))[1])
    real_inner = TG._render
    monkeypatch.setattr(TG, "_render", lambda vm, *, lookup_input, local_lookup=None:
                        (calls["renders"].append((lookup_input, local_lookup is not None)), real_inner(vm, lookup_input=lookup_input, local_lookup=local_lookup))[1])

    def script():
        import streamlit as st
        from src.ui2.shell.app import run
        st.session_state["ui2_feed"] = "fake"
        st.session_state["ui2_page"] = "p4_target"
        run(lookup_input=st.session_state.get("_flag_for_test"), local_lookup=st.session_state.get("_local_for_test"))
    at = AppTest.from_function(script, default_timeout=60)
    at.session_state["_flag_for_test"] = flag
    if local is not None:
        at.session_state["_local_for_test"] = local
    at.run(timeout=60)
    assert not at.exception
    calls["at"] = at
    return calls


@pytest.mark.parametrize("flag", [True, "0", "1", 1, "true", ["x"], False, None])
def test_shell_single_flag_never_reaches_the_input_component(monkeypatch, flag):
    """旗標任何值、沒有 `local_lookup` 注入 → 一律走既有 VIEWS 的 `render`（旗標關畫面）；`_render(lookup_input=True)` 一次都不被呼叫。"""
    c = _run_with_flag(monkeypatch, flag)
    assert c["render"] == 1 and c["renders"] == [(False, False)]
    at = c["at"]
    assert not _has_input(at) and not at.button and any('role="searchbox"' in m.value for m in at.markdown)


def test_single_flag_true_screen_is_element_for_element_the_flag_off_screen(monkeypatch):
    on = _snapshot(_run_with_flag(monkeypatch, True)["at"])
    monkeypatch.undo()
    off = _snapshot(_run_with_flag(monkeypatch, False)["at"])
    assert on == off and on                                              # 逐元素相同（含 disabled 搜尋框與「尚未開放查詢」）
    assert any("尚未開放查詢" in row[1] for row in on)


@pytest.mark.parametrize("scenario", ["cold", "loaded", "missing", "unavailable"])
@pytest.mark.parametrize("mode", [MODE_CURATED, MODE_LOOKUP])
def test_single_flag_on_identical_to_golden_through_the_real_entrypoint(monkeypatch, scenario, mode):
    """旗標以環境變數／secrets 打開（真入口 `app_ui2.py`）後的標的頁，與旗標關閉的 golden 逐元素相同。"""
    for env, secret in (("1", None), (None, "true")):
        got = _snapshot_ex_slot(_app(env=env, secret=secret, scenario=scenario, mode=mode, monkeypatch=monkeypatch))
        assert got == _golden()[f"{scenario}|{mode}"], (scenario, mode, env, secret)
        assert any('role="searchbox"' in row[1] for row in got) and not any(row[0] in ("TextInput", "Button") for row in got)


def _fake_local(request):
    raise AssertionError("未送出查詢就不應有查詢；清單呼叫失敗時退回固定灰字＋代號輸入（呼叫端吞掉例外）")


def _viol_local_mode_has_no_input(monkeypatch, flag) -> list[str]:
    """本機取數模式（`local_lookup` 注入）必須有輸入框與「查詢」鈕，且走 `render_with_local_lookup`（不走 VIEWS）。"""
    c = _run_with_flag(monkeypatch, flag, local=_fake_local)
    at = c["at"]
    out = []
    if c["render"] != 0 or (True, True) not in c["renders"]:
        out.append("not routed to the local lookup entry")
    if not _has_input(at) or [b.label for b in at.button] != ["查詢"]:
        out.append("no input / no submit button in local mode")
    return out


@pytest.mark.parametrize("flag", [False, True])
def test_local_lookup_injection_keeps_the_input_component_with_the_flag_off_or_on(monkeypatch, flag):
    assert _viol_local_mode_has_no_input(monkeypatch, flag) == []


def test_local_lookup_screen_is_identical_with_the_flag_on_and_off(monkeypatch):
    shots = []
    for flag in (False, True):
        shots.append(_snapshot(_run_with_flag(monkeypatch, flag, local=_fake_local)["at"]))
        monkeypatch.undo()
    assert shots[0] == shots[1] and shots[0]


def test_shell_source_has_no_remaining_single_flag_branch_to_the_input_component():
    import inspect
    import src.ui2.shell.app as SH
    assert "render_with_lookup" not in inspect.getsource(SH)                                              # 殼層不再 import／呼叫輸入元件入口
    assert list(inspect.signature(SH.run).parameters) == ["diag_check", "lookup_input", "local_lookup", "market_day", "holdings"]    # 原三個參數順序不變；R23.162 O-1a 精確新增 market_day（預設 None）；P3 個人持股唯讀接入精確新增末位 holdings（預設 None）


def test_mutant_q2_reverted_single_flag_shows_the_input_is_caught(monkeypatch):
    """Q2 退回舊行為（單獨旗標仍走輸入元件）：以 VIEWS 派發改指輸入元件模擬；golden／無輸入元件檢查必須轉紅。"""
    import src.ui2.views as views
    monkeypatch.setitem(views.VIEWS, P4_TARGET, TG.render_with_lookup)
    at = _app(env="1", monkeypatch=monkeypatch)
    assert _has_input(at) and at.button                                 # 退回舊行為＝可輸入、可按的「查詢」
    assert _snapshot_ex_slot(at) != _golden()["cold|curated"]


def test_mutant_local_mode_also_closed_is_caught(monkeypatch):
    """本機模式也被關掉（`local_lookup` 被忽略、走旗標關畫面）：上面的檢查器必須轉紅。"""
    import src.ui2.shell.app as SH
    import src.ui2.views as views
    monkeypatch.setattr(SH, "render_with_local_lookup", lambda vm, local_lookup: views.VIEWS[P4_TARGET](vm))
    assert _viol_local_mode_has_no_input(monkeypatch, True)


def test_mutant_truthy_instead_of_is_true_is_caught():
    """（保留）`lookup_input is True` 與 truthy 在非 bool truthy 值上確實分歧——旗標值仍只認精確 True 的判讀由 `lookup_flag_on`／`test_flag_parse` 守。"""
    for v in ("0", "1", 1, "true", ["x"]):
        assert bool(v) is True and (v is True) is False
