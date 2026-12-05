"""P3 個人持股唯讀接入 —— L3 `_load_section`／`_cookie_raw`：「未設定」與「真出錯」不得混成同一個 None（CLAUDE.md §1）。

原本兩處都是 `except Exception: return None`：secrets 檔 TOML 壞掉、區段型別錯、cookie 取得出錯，全被當成「沒設定」靜默吞掉。
現在：
- `_load_section` 只把「區段不存在」與「沒有任何 secrets 檔／目錄」（`FileNotFoundError`，實為 `StreamlitSecretNotFoundError`）當未設定；
  **TOML 壞掉**（同一個 Streamlit 例外類別，但帶 `__cause__`）與其他例外都不吞。
- `_cookie_raw` 不接例外（Streamlit 1.56／1.59 的 `st.context.cookies` 在無 script run context 時回空 mapping、`.get` 缺鍵回 None，
  沒有任何預期的例外類別代表「沒有 cookie」）。
- 「未設定」路徑**不記 log**（每個 rerun 都會走到，記了會洗版）；非預期例外走 fail-closed：錯誤面板、token 丟棄、
  log 只有固定原因碼＋類別名、**無例外訊息／秘密**。

全部合成值；沒有真帳號／真 secrets。真 `streamlit.runtime.secrets.Secrets` 實例＋暫存目錄的 secrets.toml（合成內容）驗證真類別。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import logging
import pathlib

import pytest
import streamlit as st

from shared import sheet_readonly_oauth_policy as P
from shared.ui2_contract.holdings_auth import HoldingsAuthState as S
from src.data.portfolio import sheet_readonly_client as C
from src.services import ui2_holdings_readonly_service as SVC
from tests.fixtures.sheet_readonly_fake_transport import SECRETS_SECTION_OK, SYNTH_ACCESS_TOKEN
from tests.test_p3_holdings_service import Browser, FakeTransport, login, transport

SECRET_STRS = ("SECRET-IN-MESSAGE", "SYNTH-CLIENT-SECRET-XYZ", "owner.secret@example.invalid", "SHEET-ID-1AbCdEfGhIjKlMnOp",
               "Bearer ya29.SECRETTOKEN", SYNTH_ACCESS_TOKEN)
POISON = " | ".join(SECRET_STRS)


def _real_secrets(monkeypatch, tmp_path, toml_text: "str | None"):
    """用**真的** Streamlit `Secrets` 實例，讀暫存目錄裡的 secrets.toml（None＝沒有檔案）。回傳該實例。

    隔離方式（不依賴 HOME／cwd／import 時機）：把 `Secrets._parse` 讀的 `config.get_option("secrets.files")`
    固定成「只有這一個暫存路徑」，其他選項透傳原函式；每次都建新的 `Secrets()`。
    ⚠️ 為什麼不能靠 `setenv("HOME")`／`chdir`：`secrets.files` 預設值是動態算的（讀當下的 HOME／cwd），
    但全 repo 同批跑時，`tests/test_d6_diagnostic_no_secret_display.py`、`tests/test_sec3_scrub_legacy_pages.py`、
    `tests/test_v2_silent_fail_b11_hold_misc.py` 會 `config.set_option("secrets.files", <先前 get_option 的值>)` 還原——
    `set_option` 會把該選項凍成常數（之後不再跟著 HOME／cwd 走），於是本檔改 HOME／cwd 無效、讀到別的路徑。
    """
    from streamlit.runtime import secrets as secrets_mod
    from streamlit.runtime.secrets import Secrets

    secrets_path = tmp_path / ".streamlit" / "secrets.toml"
    secrets_path.parent.mkdir(parents=True, exist_ok=True)
    if toml_text is not None:
        secrets_path.write_text(toml_text, encoding="utf-8")
    real_get_option = secrets_mod.config.get_option

    def _get_option(key):
        return [str(secrets_path)] if key == "secrets.files" else real_get_option(key)

    monkeypatch.setattr(secrets_mod.config, "get_option", _get_option)
    secrets = Secrets()
    monkeypatch.setattr(st, "secrets", secrets, raising=False)
    return secrets


def _own_records(caplog):
    """排除 Streamlit 自己的 logger（例如無 ScriptRunContext 的內建警告）；只看本專案程式寫的 log。"""
    return [r for r in caplog.records if not r.name.startswith("streamlit")]


def _no_log(caplog) -> None:
    assert _own_records(caplog) == [], [r.getMessage() for r in _own_records(caplog)]


def _fail_closed_log(caplog, exc_name: str) -> None:
    """log 只有固定原因碼＋類別名，沒有秘密／訊息。"""
    msgs = [r.getMessage() for r in _own_records(caplog)]
    assert msgs == [f"holdings_readonly reason={P.REASON_UNEXPECTED_ERROR} exc={exc_name}"], msgs
    for rec in _own_records(caplog):
        assert rec.exc_info is None and rec.exc_text is None and rec.stack_info is None
        text = repr(sorted(rec.__dict__.items(), key=lambda kv: kv[0]))
        for s in SECRET_STRS:
            assert s not in text


def _assert_error_panel(panel, b: Browser) -> None:
    assert panel.read.auth.state is S.ERROR and panel.read.auth.reason_code == P.REASON_UNEXPECTED_ERROR
    assert P.SESSION_KEY_TOKENS not in b.session                                  # token 丟棄
    assert panel.read.rows == ()


# ════════════════════════════════════════════════════════════════════
# (a) 未設定的各情境：回 None／UNCONFIGURED、0 次網路、不記任何 log
# ════════════════════════════════════════════════════════════════════
def test_unconfigured_no_secrets_file_real_streamlit_returns_none_and_logs_nothing(monkeypatch, tmp_path, caplog):
    _real_secrets(monkeypatch, tmp_path, None)
    with caplog.at_level(logging.DEBUG):
        assert SVC._load_section() is None
        t, b = FakeTransport(), Browser()
        panel = SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query, cookies=b.cookies)
    assert panel.read.auth.state is S.UNCONFIGURED and not panel.configured and panel.login_url is None
    assert t.calls == [] and b.session == {}
    _no_log(caplog)


def test_unconfigured_missing_section_real_streamlit_returns_none_and_logs_nothing(monkeypatch, tmp_path, caplog):
    _real_secrets(monkeypatch, tmp_path, 'other = "x"\n')
    with caplog.at_level(logging.DEBUG):
        assert SVC._load_section() is None
        t, b = FakeTransport(), Browser()
        panel = SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query, cookies=b.cookies)
    assert panel.read.auth.state is S.UNCONFIGURED and t.calls == [] and panel.login_url is None
    _no_log(caplog)


def test_unconfigured_secrets_file_missing_exception_class_is_filenotfound_subclass(monkeypatch, tmp_path):
    """釘住實測事實：沒有 secrets 檔時 `st.secrets.get(...)` 丟的是 `StreamlitSecretNotFoundError`，且是 `FileNotFoundError` 子類、沒有 `__cause__`。"""
    from streamlit.errors import StreamlitSecretNotFoundError
    secrets = _real_secrets(monkeypatch, tmp_path, None)
    with pytest.raises(StreamlitSecretNotFoundError) as ei:
        secrets.get(P.SECRETS_SECTION)
    assert isinstance(ei.value, FileNotFoundError) and ei.value.__cause__ is None


def test_present_but_empty_section_is_not_swallowed_into_a_crash(monkeypatch, tmp_path, caplog):
    _real_secrets(monkeypatch, tmp_path, f"[{P.SECRETS_SECTION}]\n")
    with caplog.at_level(logging.DEBUG):
        assert SVC._load_section() == {}
    t, b = FakeTransport(), Browser()
    assert SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query,
                                     cookies=b.cookies).read.auth.state is S.UNCONFIGURED
    _no_log(caplog)


def test_unconfigured_plain_none_and_filenotfound_from_fake_secrets_log_nothing(monkeypatch, caplog):
    class NoFile:
        def get(self, *_a, **_k):
            raise FileNotFoundError("no secrets file")

    class NoSection:
        def get(self, *_a, **_k):
            return None

    for fake in (NoFile(), NoSection()):
        monkeypatch.setattr(st, "secrets", fake, raising=False)
        with caplog.at_level(logging.DEBUG):
            assert SVC._load_section() is None
        _no_log(caplog)


def test_cookie_missing_or_no_script_context_returns_none_and_does_not_raise(caplog):
    """沒有 cookie（注入空 mapping／真 `st.context.cookies` 在無 script run context 下）＝ None，不丟、不記 log。"""
    with caplog.at_level(logging.DEBUG):
        assert SVC._cookie_raw({}) is None
        assert SVC._cookie_raw({"other": "x"}) is None
        assert SVC._cookie_raw(None) is None                       # 真 st.context.cookies（pytest 無 ScriptRunContext）
        assert SVC._cookie_raw({P.XSRF_COOKIE_NAME: "v"}) == "v"
    _no_log(caplog)


def test_no_cookie_still_fails_closed_without_login_link_and_without_log(caplog):
    """既有行為不變：未設定的正常流程裡「沒有 cookie」＝ no_browser_binding（顯式原因、無登入鈕），不是例外、不記 log。"""
    b = Browser()
    b.cookies = {}
    t = transport()
    with caplog.at_level(logging.DEBUG):
        panel = b.run(t)
    assert panel.login_url is None and panel.read.auth.reason_code == P.REASON_NO_BROWSER_BINDING and t.calls == []
    assert not any("unexpected" in r.getMessage() for r in _own_records(caplog))


# ════════════════════════════════════════════════════════════════════
# (b) 非預期例外：不吞 → fail closed（錯誤面板、token 丟棄、log 只有原因碼＋類別名、無秘密）
# ════════════════════════════════════════════════════════════════════
class _Weird(RuntimeError):
    pass


@pytest.mark.parametrize("exc_cls", [RuntimeError, _Weird, KeyError, AttributeError, PermissionError, OSError, ValueError, TypeError])
def test_unexpected_secrets_exception_is_not_swallowed_and_fails_closed_without_leaking(monkeypatch, caplog, capsys, exc_cls):
    class Boom:
        def get(self, *_a, **_k):
            raise exc_cls(POISON)

    b, t = Browser(), transport()
    panel = login(b, t)                                              # 先真的登入，session 內有 token
    assert panel.read.auth.state is S.AUTHORIZED and P.SESSION_KEY_TOKENS in b.session
    monkeypatch.setattr(st, "secrets", Boom(), raising=False)
    with caplog.at_level(logging.DEBUG):
        after = SVC.run_holdings_readonly(transport=t, now=b.now, session=b.session, query_params=b.query, cookies=b.cookies)
    _assert_error_panel(after, b)
    _fail_closed_log(caplog, exc_cls.__name__)
    out = capsys.readouterr()
    for s in SECRET_STRS:
        assert s not in out.out and s not in out.err
    assert any(c.method == "POST" and c.url == P.URL_REVOKE for c in t.calls)    # 盡力撤銷


def test_malformed_toml_is_a_real_error_not_unconfigured(monkeypatch, tmp_path, caplog):
    """secrets 檔存在但壞掉：Streamlit 丟同一個 `StreamlitSecretNotFoundError`，但帶 `__cause__` → 不得被當成未設定。"""
    from streamlit.errors import StreamlitSecretNotFoundError
    secrets = _real_secrets(monkeypatch, tmp_path, "this is = = not toml\n")
    with pytest.raises(StreamlitSecretNotFoundError) as ei:
        SVC._load_section()
    assert ei.value.__cause__ is not None
    t, b = FakeTransport(), Browser()
    with caplog.at_level(logging.DEBUG):
        panel = SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query, cookies=b.cookies)
    _assert_error_panel(panel, b)
    assert panel.read.auth.state is not S.UNCONFIGURED
    _fail_closed_log(caplog, "StreamlitSecretNotFoundError")
    assert t.calls == []                                             # 沒有 token → 也沒有任何網路


def test_section_with_wrong_type_is_a_real_error_not_unconfigured(monkeypatch, tmp_path, caplog):
    _real_secrets(monkeypatch, tmp_path, f'{P.SECRETS_SECTION} = "not a table"\n')
    with pytest.raises(ValueError):
        SVC._load_section()
    t, b = FakeTransport(), Browser()
    with caplog.at_level(logging.DEBUG):
        panel = SVC.run_holdings_readonly(transport=t, session=b.session, query_params=b.query, cookies=b.cookies)
    _assert_error_panel(panel, b)
    _fail_closed_log(caplog, "ValueError")


@pytest.mark.parametrize("exc_cls", [RuntimeError, _Weird, AttributeError, KeyError, OSError])
def test_unexpected_cookie_exception_is_not_swallowed_and_fails_closed_without_leaking(monkeypatch, caplog, capsys, exc_cls):
    class BoomCookies:
        def get(self, *_a, **_k):
            raise exc_cls(POISON)

    b, t = Browser(), transport()
    panel = login(b, t)
    assert panel.read.auth.state is S.AUTHORIZED and P.SESSION_KEY_TOKENS in b.session
    b.callback("ro1.whatever")                                       # 回呼參數 → 讀 cookie 算瀏覽器綁定值（token 在 session 內）
    with caplog.at_level(logging.DEBUG):
        after = SVC.run_holdings_readonly(transport=t, now=b.now, section=SECRETS_SECTION_OK, session=b.session,
                                          query_params=b.query, cookies=BoomCookies())
    _assert_error_panel(after, b)
    _fail_closed_log(caplog, exc_cls.__name__)
    out = capsys.readouterr()
    for s in SECRET_STRS:
        assert s not in out.out and s not in out.err


def test_unexpected_cookie_exception_from_real_st_context_path_fails_closed(monkeypatch, caplog):
    """cookies 沒注入（產品路徑）→ 走 `st.context.cookies`；它若真的丟，也不得被當成「沒有 cookie」。"""
    class BoomContext:
        @property
        def cookies(self):
            raise RuntimeError(POISON)

    monkeypatch.setattr(st, "context", BoomContext(), raising=False)
    t, b = FakeTransport(), Browser()
    with caplog.at_level(logging.DEBUG):
        panel = SVC.run_holdings_readonly(transport=t, section=SECRETS_SECTION_OK, session=b.session, query_params=b.query)
    _assert_error_panel(panel, b)
    _fail_closed_log(caplog, "RuntimeError")


# ════════════════════════════════════════════════════════════════════
# (c) 靜態守衛（突變用）：兩個函式不得再有 `except Exception`／裸 except／BaseException
# ════════════════════════════════════════════════════════════════════
def _broad_handlers(source: str, fn_name: str) -> list[int]:
    out: list[int] = []
    for fn in [n for n in ast.walk(ast.parse(source)) if isinstance(n, ast.FunctionDef) and n.name == fn_name]:
        for h in [n for n in ast.walk(fn) if isinstance(n, ast.ExceptHandler)]:
            names = [] if h.type is None else [n.id for n in ast.walk(h.type) if isinstance(n, ast.Name)]
            if h.type is None or {"Exception", "BaseException"} & set(names):
                out.append(h.lineno)
    return out


SRC = pathlib.Path(SVC.__file__).read_text(encoding="utf-8")


@pytest.mark.parametrize("fn_name", ["_load_section", "_cookie_raw"])
def test_no_broad_except_in_unconfigured_probes(fn_name):
    assert _broad_handlers(SRC, fn_name) == []


def test_static_guard_has_teeth():
    mutated = SRC.replace("except FileNotFoundError as exc:", "except Exception as exc:", 1)
    assert mutated != SRC and _broad_handlers(mutated, "_load_section")
