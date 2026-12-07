"""R7-THEME-IMPL（客戶核准 #1199 c7480537551 ①）：明暗主題的網址 `theme` 白名單鏡像——非瀏覽器層測試。

釘住：只讀精確 `dark`；其餘（缺值／light／空／大小寫／空白／多值／非法）一律明亮且不回顯；鏡像只增刪 `theme` 一鍵、
其他參數原樣保留、不寫 `theme=light`；真殼 AppTest 下首跑 session 寫入不增加；換頁／其他參數不影響主題；原始碼不含授權／帳號語彙。
"""
from __future__ import annotations

import ast
import inspect
import pathlib

import pytest

from src.ui2.shell import app as A

ROOT = pathlib.Path(__file__).resolve().parent.parent


class _FakeParams:
    """最小 `st.query_params` 替身：多值字典（保留重複鍵），支援 get_all／in／[]=／del。"""

    def __init__(self, data=None):
        self.d = {k: list(v) for k, v in (data or {}).items()}

    def get_all(self, k):
        return list(self.d.get(k, []))

    def __contains__(self, k):
        return k in self.d

    def __setitem__(self, k, v):
        self.d[k] = [v]

    def __delitem__(self, k):
        del self.d[k]


class _Boom:
    def get_all(self, k):
        raise RuntimeError("boom")

    def __contains__(self, k):
        raise RuntimeError("boom")

    def __setitem__(self, k, v):
        raise RuntimeError("boom")

    def __delitem__(self, k):
        raise RuntimeError("boom")


def _patch(monkeypatch, params, dark=None):
    state = {} if dark is None else {A.KEY_DARK: dark}
    monkeypatch.setattr(A.st, "query_params", params, raising=False)
    monkeypatch.setattr(A.st, "session_state", state, raising=False)
    return state


@pytest.mark.parametrize("vals,expected", [
    (["dark"], True),
    ([], False), (["light"], False), ([""], False), (["Dark"], False), (["DARK"], False),
    ([" dark"], False), (["dark "], False), (["dark\n"], False), (["darker"], False), (["1"], False),
    (["true"], False), (["<script>"], False),
    (["dark", "dark"], False), (["dark", "light"], False), (["light", "dark"], False),
])
def test_only_exact_single_dark_is_dark(monkeypatch, vals, expected):
    _patch(monkeypatch, _FakeParams({"theme": vals} if vals else {}))
    assert A._theme_from_url_is_dark() is expected


def test_read_failure_is_light(monkeypatch):
    _patch(monkeypatch, _Boom())
    assert A._theme_from_url_is_dark() is False


def test_other_params_never_make_dark(monkeypatch):
    _patch(monkeypatch, _FakeParams({"dark": ["1"], "ui2_dark": ["true"], "ui2_dev": ["dark"], "feed": ["dark"]}))
    assert A._theme_from_url_is_dark() is False


def test_mirror_dark_adds_only_theme_and_keeps_others(monkeypatch):
    p = _FakeParams({"x": ["1", "2"]})
    _patch(monkeypatch, p, dark=True)
    A._mirror_theme_to_url()
    assert p.d == {"x": ["1", "2"], "theme": ["dark"]}


def test_mirror_light_deletes_theme_never_writes_light(monkeypatch):
    p = _FakeParams({"x": ["1"], "theme": ["dark"]})
    _patch(monkeypatch, p, dark=False)
    A._mirror_theme_to_url()
    assert p.d == {"x": ["1"]}
    p2 = _FakeParams({"x": ["1"]})
    _patch(monkeypatch, p2, dark=False)
    A._mirror_theme_to_url()
    assert p2.d == {"x": ["1"]}


def test_mirror_cleans_duplicate_theme_when_dark(monkeypatch):
    p = _FakeParams({"theme": ["dark", "dark"]})
    _patch(monkeypatch, p, dark=True)
    A._mirror_theme_to_url()
    assert p.d == {"theme": ["dark"]}


def test_mirror_is_idempotent_no_rewrite(monkeypatch):
    class Spy(_FakeParams):
        n = 0

        def __setitem__(self, k, v):
            Spy.n += 1
            super().__setitem__(k, v)

    p = Spy({"theme": ["dark"]})
    _patch(monkeypatch, p, dark=True)
    A._mirror_theme_to_url()
    assert Spy.n == 0


def test_mirror_write_failure_does_not_raise(monkeypatch):
    _patch(monkeypatch, _Boom(), dark=True)
    A._mirror_theme_to_url()
    _patch(monkeypatch, _Boom(), dark=False)
    A._mirror_theme_to_url()


def test_mirror_non_bool_state_is_light_path(monkeypatch):
    p = _FakeParams({"theme": ["dark"]})
    _patch(monkeypatch, p, dark="dark")      # 非 True（含字串）一律走明亮路徑＝刪除
    A._mirror_theme_to_url()
    assert "theme" not in p.d


# ── 真殼 AppTest ──────────────────────────────────────────────────────────
def _at(qp=None):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app_ui2.py"), default_timeout=60)
    for k, v in (qp or {}).items():
        at.query_params[k] = v
    return at.run()


def test_shell_first_run_theme_dark_and_default_light():
    assert _at().session_state["ui2_dark"] is False
    assert _at({"theme": "dark"}).session_state["ui2_dark"] is True
    assert not _at({"theme": "dark"}).exception


@pytest.mark.parametrize("v", ["light", "", "Dark", "dark ", ["dark", "dark"], ["x", "dark"], "<b>dark</b>"])
def test_shell_invalid_or_duplicate_falls_back_light_and_not_echoed(v):
    at = _at({"theme": v})
    assert not at.exception
    assert at.session_state["ui2_dark"] is False
    html = " ".join(m.value for m in at.markdown)
    for s in ([v] if isinstance(v, str) else v):
        if s.startswith("<"):        # 只有獨特值才能用子字串判斷回顯（"dark " 等會與 CSS 文字巧合）
            assert s not in html


def test_shell_theme_does_not_change_page_or_feed():
    base, dark = _at(), _at({"theme": "dark"})
    assert base.session_state["ui2_page"] == dark.session_state["ui2_page"]
    assert base.session_state["ui2_feed"] == dark.session_state["ui2_feed"] == "real"


def test_shell_toggle_mirrors_to_url_and_back():
    at = _at()
    tg = [t for t in at.toggle if t.key == "ui2_dark"][0]
    tg.set_value(True).run()
    assert at.query_params.get("theme") in ("dark", ["dark"])
    tg = [t for t in at.toggle if t.key == "ui2_dark"][0]
    tg.set_value(False).run()
    assert "theme" not in at.query_params


def test_shell_other_params_do_not_make_dark():
    for qp in ({"ui2_dev": "1"}, {"feed": "fake"}, {"ui2_dark": "true"}):
        assert _at(qp).session_state["ui2_dark"] is False


def test_shell_no_extra_session_keys_from_theme():
    base = set(_at().session_state.filtered_state)
    dark = set(_at({"theme": "dark"}).session_state.filtered_state)
    assert base == dark


# ── 原始碼不變量 ─────────────────────────────────────────────────────────
def _fn_src(name):
    return inspect.getsource(getattr(A, name))


@pytest.mark.parametrize("name", ["_theme_from_url_is_dark", "_mirror_theme_to_url"])
def test_theme_functions_have_no_auth_words_and_only_theme_key(name):
    tree = ast.parse(_fn_src(name))
    idents = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    import re
    assert not [i for i in idents if re.search(r"login|logged|signed|sign_in|auth|account", i, re.I)]
    assert A.THEME_PARAM == "theme" and A.THEME_DARK == "dark"


def test_only_these_functions_touch_query_params_in_ui2_shell():
    hits = []
    for p in (ROOT / "src" / "ui2").rglob("*.py"):
        t = p.read_text(encoding="utf-8")
        if "query_params" in t:
            hits.append(str(p.relative_to(ROOT)))
    assert hits == ["src/ui2/shell/app.py"], hits
    src = (ROOT / "src/ui2/shell/app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    owners = set()
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
        if "query_params" in ast.get_source_segment(src, fn).replace(ast.get_docstring(fn) or "", ""):
            owners.add(fn.name)
    assert owners == {"_theme_from_url_is_dark", "_mirror_theme_to_url"}, owners


def test_no_cookie_storage_js_in_shell_code():
    """以 AST 檢查（不看 docstring／註解文字）：殼層程式碼不引用 cookie／components／storage 之類識別字。"""
    for p in (ROOT / "src" / "ui2" / "shell").glob("*.py"):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        idents = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert not idents & {"cookies", "components", "localStorage", "sessionStorage", "context"}, (p.name, idents & {"cookies", "components", "context"})


def test_mutation_teeth_wrong_parser_is_caught(monkeypatch):
    """負向對照：若實作改成 `vals[0]=='dark'`（接受多值）或 `.lower()`，本檔核心斷言必紅。"""
    def loose(self=None):
        v = A.st.query_params.get_all("theme")
        return bool(v) and v[0].lower() == "dark"
    _patch(monkeypatch, _FakeParams({"theme": ["dark", "dark"]}))
    assert loose() is True and A._theme_from_url_is_dark() is False
    _patch(monkeypatch, _FakeParams({"theme": ["Dark"]}))
    assert loose() is True and A._theme_from_url_is_dark() is False


def test_m7_oauth_callback_clear_keeps_theme_and_ui2_does_not_import_oauth_state():
    from src.services import ui2_holdings_readonly_service as H
    q = {"theme": "dark", "code": "x", "state": "y", "scope": "z", "authuser": "0", "sheet": "abc"}
    H._clear_callback_params(q)
    assert q == {"theme": "dark", "sheet": "abc"}
    for p in [ROOT / "app_ui2.py", *(ROOT / "src" / "ui2").rglob("*.py")]:
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):       # 只看真 import（docstring 的禁止敘述不算）
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else ([n.module or ""] + [a.name for a in n.names] if isinstance(n, ast.ImportFrom) else [])
            assert not [m for m in mods if "oauth_state" in m], p
