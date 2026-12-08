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


# ── R7-THEME-NIT-OTHERPARAMS-PIN：AST 釘「只讀／寫 theme 一鍵」＋「不回顯」擴到全部 element ───────────
THEME_FUNCS = ("_theme_from_url_is_dark", "_mirror_theme_to_url")


def _is_theme_key(node) -> bool:
    """鍵必須是 `THEME_PARAM` 名稱或字面值 "theme"。"""
    return (isinstance(node, ast.Name) and node.id == "THEME_PARAM") or (
        isinstance(node, ast.Constant) and node.value == "theme")


def _query_param_violations(src: str) -> list:
    """每個 `query_params` 的使用點，只能是 get_all(theme)／[theme]=／del [theme]／theme in；其餘（讀其他鍵、
    to_dict／items／get／整包傳出、迭代）一律違規。回傳違規名稱，供注入式負控。"""
    tree = ast.parse(src)
    parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    bad, n_uses = [], 0
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Attribute) and node.attr == "query_params"):
            continue
        n_uses += 1
        p = parent[node]
        if isinstance(p, ast.Attribute) and p.attr == "get_all":
            call = parent[p]
            if not (isinstance(call, ast.Call) and call.func is p and len(call.args) == 1 and not call.keywords
                    and _is_theme_key(call.args[0])):
                bad.append("get_all-non-theme-key")
        elif isinstance(p, ast.Subscript) and p.value is node:
            if not _is_theme_key(p.slice):
                bad.append("subscript-non-theme-key")
        elif isinstance(p, ast.Compare) and p.comparators and p.comparators[0] is node:
            if not (len(p.ops) == 1 and isinstance(p.ops[0], ast.In) and _is_theme_key(p.left)):
                bad.append("contains-non-theme-key")
        else:
            bad.append("other-use:" + type(p).__name__)
    if n_uses == 0:
        bad.append("no-query-params-use")
    return bad


def test_theme_functions_read_and_write_only_the_theme_key():
    for name in THEME_FUNCS:
        assert _query_param_violations(inspect.getsource(getattr(A, name)).lstrip()) == [], name
    # 兩函式合起來確實有讀＋寫＋刪（防止守衛空轉）
    assert "get_all(THEME_PARAM)" in inspect.getsource(A._theme_from_url_is_dark)
    mirror = inspect.getsource(A._mirror_theme_to_url)
    assert "del st.query_params[THEME_PARAM]" in mirror and "st.query_params[THEME_PARAM] = THEME_DARK" in mirror


@pytest.mark.parametrize("name,old,new,expect", [
    ("_theme_from_url_is_dark", "get_all(THEME_PARAM)", 'get_all("ui2_dev")', "get_all-non-theme-key"),
    ("_theme_from_url_is_dark", "get_all(THEME_PARAM)", "to_dict()", "other-use:Attribute"),
    ("_theme_from_url_is_dark", "get_all(THEME_PARAM)", "get_all(THEME_PARAM, 'x')", "get_all-non-theme-key"),
    ("_mirror_theme_to_url", "del st.query_params[THEME_PARAM]", 'del st.query_params["x"]', "subscript-non-theme-key"),
    ("_mirror_theme_to_url", "THEME_PARAM in st.query_params", '"x" in st.query_params', "contains-non-theme-key"),
    ("_mirror_theme_to_url", "st.query_params[THEME_PARAM] = THEME_DARK", "st.query_params.update(x=1)", "other-use:Attribute"),
])
def test_query_param_ast_guard_negative_controls(name, old, new, expect):
    src = inspect.getsource(getattr(A, name)).lstrip()
    assert old in src, old
    assert expect in _query_param_violations(src.replace(old, new, 1))


def test_query_param_ast_guard_catches_whole_object_leak():
    assert "other-use:Call" in _query_param_violations("def f():\n    return dict(st.query_params)\n")
    assert "other-use:For" in _query_param_violations("def f():\n    for k in st.query_params:\n        pass\n")
    assert "no-query-params-use" in _query_param_violations("def f():\n    return 1\n")


def _all_leaf_elements(node):
    children = getattr(node, "children", None)
    if children is None:
        yield node
    else:
        for c in children.values():
            yield from _all_leaf_elements(c)


def _element_text(el) -> str:
    return str(getattr(el, "proto", el))


def _echo_violations(texts, probe: str) -> list:
    return [i for i, t in enumerate(texts) if probe in t]


@pytest.mark.parametrize("probe", ["ZQPROBE9", "<i>ZQPROBE9</i>", "darkZQPROBE9"])
def test_shell_invalid_theme_value_not_echoed_in_any_element(probe):
    """不只 markdown：main＋sidebar 的**全部 element**（含 toggle／radio 等 widget 的 proto）都不得含 theme 原值。"""
    at = _at({"theme": probe})
    assert not at.exception and at.session_state["ui2_dark"] is False
    texts = [_element_text(e) for e in [*_all_leaf_elements(at.main), *_all_leaf_elements(at.sidebar)]]
    assert len(texts) >= 5, "守衛空轉：element 數過少"
    assert {type(e).__name__ for e in _all_leaf_elements(at.main)} >= {"Toggle", "Markdown"}
    assert _echo_violations(texts, probe) == []


def test_echo_guard_negative_controls():
    texts = ["body: ok", "label: x"]
    assert _echo_violations(texts, "ZQPROBE9") == []
    assert _echo_violations(texts + ["body: ZQPROBE9"], "ZQPROBE9") == [2]            # 注入於 markdown 類
    assert _echo_violations(["label: ZQPROBE9"] + texts, "ZQPROBE9") == [0]           # 注入於 widget label 類


# ══════════════════════════════════════════════════════════════════
# W-PROD-R7-1435-TESTS｜M12 突變負控自動化（#1435 原為「暫時改壞後手動確認會紅」）
# 對 `app.py` 的兩個 theme 函式做**原始碼文字突變**（在記憶體內 exec，不寫檔、不動 src），
# 以同一組行為不變量判定：原版＝空清單；每個突變必須回傳**指定**的違規名稱（證明守衛會咬）。
# ══════════════════════════════════════════════════════════════════
_PARSE_CASES = [
    (["dark"], True), ([], False), (["light"], False), ([""], False), (["Dark"], False), ([" dark"], False),
    (["darker"], False), (["1"], False), (["<script>"], False), (["dark", "dark"], False), (["dark", "light"], False),
]


def _mutant(name: str, old: str, new: str):
    """回傳把函式原始碼中 `old` 精確換成 `new`（必須恰出現一次）後在 app 模組命名空間重新定義的函式。"""
    src = inspect.getsource(getattr(A, name))
    assert src.count(old) == 1, (name, old)
    ns = dict(vars(A))
    exec(compile(src.replace(old, new), f"<mutant:{name}>", "exec"), ns)
    return ns[name]


def _theme_invariants(parse, mirror, monkeypatch) -> list:
    """行為不變量；回傳違規名稱清單（空＝符合）。"""
    bad = []
    for vals, expected in _PARSE_CASES:
        _patch(monkeypatch, _FakeParams({"theme": vals} if vals else {}))
        if parse() is not expected:
            bad.append("whitelist")
            break

    class Spy(_FakeParams):
        writes: list = []

        def __setitem__(self, k, v):
            Spy.writes.append((k, v))
            super().__setitem__(k, v)

    Spy.writes = []
    p = Spy({"x": ["1"], "theme": ["dark"]})
    _patch(monkeypatch, p, dark=False)
    mirror()
    if any(v != "dark" for _, v in Spy.writes) or p.d != {"x": ["1"]}:
        bad.append("light-write-or-not-deleted")
    Spy.writes = []
    p = Spy({"theme": ["dark"]})
    _patch(monkeypatch, p, dark=True)
    mirror()
    if Spy.writes:
        bad.append("rewrite-when-already-dark")
    return bad


def test_theme_invariants_pass_on_real_implementation(monkeypatch):
    assert _theme_invariants(A._theme_from_url_is_dark, A._mirror_theme_to_url, monkeypatch) == []


@pytest.mark.parametrize("mutant_id,fn,old,new,expect", [
    ("M12-1 寫入 theme=light", "_mirror_theme_to_url",
     "elif THEME_PARAM in st.query_params:\n            del st.query_params[THEME_PARAM]",
     "else:\n            st.query_params[THEME_PARAM] = \"light\"", "light-write-or-not-deleted"),
    ("M12-2 不白名單（任何非空即暗）", "_theme_from_url_is_dark",
     "return len(vals) == 1 and vals[0] == THEME_DARK", "return len(vals) == 1 and vals[0] != \"\"", "whitelist"),
    ("M12-4 每次補寫（拿掉冪等判斷）", "_mirror_theme_to_url",
     "if st.query_params.get_all(THEME_PARAM) != [THEME_DARK]:\n                st.query_params[THEME_PARAM] = THEME_DARK",
     "st.query_params[THEME_PARAM] = THEME_DARK", "rewrite-when-already-dark"),
])
def test_m12_mutants_are_caught_by_named_invariant(monkeypatch, mutant_id, fn, old, new, expect):
    mutated = _mutant(fn, old, new)
    parse = mutated if fn == "_theme_from_url_is_dark" else A._theme_from_url_is_dark
    mirror = mutated if fn == "_mirror_theme_to_url" else A._mirror_theme_to_url
    assert expect in _theme_invariants(parse, mirror, monkeypatch), mutant_id


def test_m12_3_echo_raw_value_mutant_is_caught_by_all_element_echo_guard(monkeypatch):
    """M12-3 回顯原值：突變版在解析時把原值寫進 st.markdown；真殼全 element 回顯守衛必須抓到（原版＝空）。"""
    probe = "ZQPROBE9"

    def violations():
        at = _at({"theme": probe})
        assert not at.exception
        texts = [_element_text(e) for e in [*_all_leaf_elements(at.main), *_all_leaf_elements(at.sidebar)]]
        return _echo_violations(texts, probe)

    assert violations() == []
    echo = _mutant("_theme_from_url_is_dark", "vals = st.query_params.get_all(THEME_PARAM)",
                   "vals = st.query_params.get_all(THEME_PARAM)\n        st.markdown(str(vals))")
    monkeypatch.setattr(A, "_theme_from_url_is_dark", echo)
    assert violations() != []


# ══════════════════════════════════════════════════════════════════
# W-PROD-DARK-FIRSTPAINT-FIX｜暗色首繪：session 值在同一個 CSS 元素內直接給暗色變數（不等 toggle 進 DOM）
# ══════════════════════════════════════════════════════════════════
def _css_vars(block: str) -> dict:
    import re
    return dict(re.findall(r"(--ui2-[a-z0-9-]+):([^;}]+)", block))


def _css_py_dark_block() -> str:
    import re
    from src.ui2.shell import css as C
    m = re.search(r"\.stApp:has\(\.st-key-ui2_dark input:checked\)\{(--ui2-bg:[^}]*)\}", C.CSS)
    assert m, "css.py 暗色規則找不到"
    return m.group(1)


def _dark_drift(firstpaint: str, css_block: str) -> list:
    a, b = _css_vars(firstpaint), _css_vars(css_block)
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def test_dark_firstpaint_values_equal_css_py_dark_rule():
    assert _dark_drift(A.DARK_FIRSTPAINT_CSS, _css_py_dark_block()) == []
    assert len(_css_vars(A.DARK_FIRSTPAINT_CSS)) >= 15            # 守衛空轉防線


def test_dark_firstpaint_drift_negative_controls():
    ref = _css_py_dark_block()
    assert _dark_drift(ref.replace("#0D1420", "#0D1421", 1), ref) == ["--ui2-bg"]          # 值被改
    assert _dark_drift(ref.replace("--ui2-unk:#9CAFC4", ""), ref) == ["--ui2-unk"]         # 漏一個變數
    assert _dark_drift(ref + ";--ui2-extra:#000", ref) == ["--ui2-extra"]                   # 多一個變數


def _css_element_texts(at) -> list:
    return [m.value for m in at.markdown if "<style>" in m.value and ".stApp" in m.value]


def test_shell_dark_first_css_element_carries_dark_vars_default_does_not():
    dark = _css_element_texts(_at({"theme": "dark"}))
    light = _css_element_texts(_at())
    assert dark and light
    assert A.DARK_FIRSTPAINT_CSS in dark[0]                               # 第一個 CSS 元素就含暗色變數（不加新元素）
    assert A.DARK_FIRSTPAINT_CSS not in light[0] and A.DARK_FIRSTPAINT_CSS not in "".join(light)
    assert len(dark) == len(light)                                          # 元素個數不變（版面零差異）


def test_shell_dark_vars_follow_session_toggle_back_to_light():
    at = _at({"theme": "dark"})
    assert A.DARK_FIRSTPAINT_CSS in _css_element_texts(at)[0]
    at.session_state["ui2_dark"] = False
    at.run()
    assert not at.exception
    assert A.DARK_FIRSTPAINT_CSS not in "".join(_css_element_texts(at))     # 回明亮＝不輸出
    at.session_state["ui2_dark"] = True
    at.run()
    assert A.DARK_FIRSTPAINT_CSS in _css_element_texts(at)[0]


@pytest.mark.parametrize("v", ["light", "Dark", "dark ", ["dark", "dark"], "<b>dark</b>"])
def test_shell_non_whitelisted_theme_never_emits_dark_vars(v):
    assert A.DARK_FIRSTPAINT_CSS not in "".join(_css_element_texts(_at({"theme": v})))


def test_dark_firstpaint_emitted_only_when_session_is_exactly_true():
    src = inspect.getsource(A.run)
    assert 'st.session_state[KEY_DARK] is True' in src and "DARK_FIRSTPAINT_CSS" in src
    first_css = src.index("st.markdown(CSS")
    assert src.index("_theme_from_url_is_dark()") < first_css               # 初始化在 CSS 注入之前
