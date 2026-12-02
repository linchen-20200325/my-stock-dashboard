"""`tools/ui2_finmind_preflight.py`（本機啟動預檢：有效 `secrets.files` 必須恰為單一專用空 TOML）的合成測試。

全部合成：零外連、零真 token、零真 secrets；不啟動 Streamlit 伺服器、不 bind 埠
（整合測試把 `bootstrap.run`／`run_asgi_app` 換成「記錄後立即 exit」的 stub，並以 `sys.addaudithook` 記錄任何 `socket.*` 事件）。
測試**不證明**：真 FinMind 取數、Cloud、macOS／Windows、其他 Streamlit 版本、啟動後專用檔被改（那些是 NV，見預檢 docstring）。

兩版 Streamlit 的跑法：用各自 venv 的 python 執行本檔（`python -m pytest -p no:cacheprovider -q tests/test_ui2_finmind_preflight.py`）。
"""
from __future__ import annotations

import ast
import builtins
import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
PF_PATH = ROOT / "tools" / "ui2_finmind_preflight.py"
SENTINEL = "PFSENTINEL-9f3a7c1d"


def _load():
    spec = importlib.util.spec_from_file_location("ui2_finmind_preflight_under_test", PF_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pf = _load()


# ═════════════════════════════ 單元：check()（假 config） ═════════════════════════════

def cfg_of(files, where="command-line argument or environment variable", addr="127.0.0.1"):
    """假 config：`secrets.files` → files、`server.address` → addr。"""
    return SimpleNamespace(get_option=lambda k: addr if k == "server.address" else files, get_where_defined=lambda k: where)


def put(path, data, final_mode=0o400):
    """寫專用檔內容後把權限收回（預檢要求專用檔無任何寫入位；root 下 0400 仍可被我們寫，故先放寬再收回）。"""
    os.chmod(path, 0o600)
    Path(path).write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    os.chmod(path, final_mode)


@pytest.fixture()
def ded(tmp_path):
    d = tmp_path.resolve() / "ded"
    d.mkdir()
    f = d / "secrets.toml"
    f.write_bytes(b"")
    os.chmod(f, 0o400)                                    # 預檢要求專用檔無任何寫入位；0644 會被拒絕（DEDICATED_FILE_WRITABLE）
    return str(f)


def run_check(dedicated, files, **kw):
    return pf.check(dedicated, cfg=cfg_of(files, **kw))


class TestCheckAllow:
    def test_exact_list(self, ded):
        rep, reasons = run_check(ded, [ded])
        assert reasons == [] and rep["effective_count"] == 1 and rep["dedicated_top_level_key_count"] == 0

    def test_exact_tuple(self, ded):                      # 旗標／環境變數實際回傳 tuple（兩版皆是）
        assert run_check(ded, (ded,))[1] == []

    def test_comment_and_blank_only_file_is_empty(self, ded):
        put(ded, "# comment\n\n   \n")
        assert run_check(ded, [ded])[1] == []

    def test_default_import_path_uses_real_streamlit_config(self, ded, monkeypatch):
        from streamlit import config
        monkeypatch.setattr(config, "get_option", lambda k: "127.0.0.1" if k == "server.address" else (ded,))
        monkeypatch.setattr(config, "get_where_defined", lambda k: "x")
        assert pf.check(ded)[1] == []


BAD_LISTS = [
    pytest.param(lambda d: None, id="none"),
    pytest.param(lambda d: [], id="empty_list"),
    pytest.param(lambda d: (), id="empty_tuple"),
    pytest.param(lambda d: d, id="plain_str"),
    pytest.param(lambda d: 123, id="int"),
    pytest.param(lambda d: {d: 1}, id="dict"),
    pytest.param(lambda d: [1], id="non_str_item"),
    pytest.param(lambda d: [d, 1], id="str_and_int"),
    pytest.param(lambda d: [d, None], id="str_and_none"),
]


class TestCheckRefuseList:
    @pytest.mark.parametrize("make", BAD_LISTS)
    def test_not_a_nonempty_str_list(self, ded, make):
        rep, reasons = run_check(ded, make(ded))
        assert "EFFECTIVE_LIST_NOT_A_NONEMPTY_STR_LIST" in reasons and rep["effective_secrets_files"] is None

    def test_default_three_layers(self, ded, tmp_path):
        d = [str(tmp_path / n / ".streamlit" / "secrets.toml") for n in "abc"]
        assert "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED" in run_check(ded, d)[1]

    @pytest.mark.parametrize("make", [
        lambda d: [d, d],                         # 重複同一項（兩個 --secrets.files）
        lambda d: [d, d + "2"],                   # 兩項
        lambda d: [d + "2"],                      # 打錯名／別的檔
        lambda d: [d + "x"],                      # 前綴相同
        lambda d: [""],                           # 空字串
        lambda d: [d + "," + d],                  # 逗號串成一項
        lambda d: ['["' + d + '"]'],              # JSON list 字串
        lambda d: [d + " " + d],                  # 空白串成一項
        lambda d: [os.path.dirname(d)],           # 目錄
        lambda d: ["secrets.toml"],               # 相對路徑
    ])
    def test_not_exactly_dedicated(self, ded, make):
        rep, reasons = run_check(ded, make(ded))
        assert "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED" in reasons

    def test_cfg_api_missing_get_where_defined(self, ded):
        cfg = SimpleNamespace(get_option=lambda k: [ded])          # 缺 get_where_defined
        rep, reasons = pf.check(ded, cfg=cfg)
        assert any(r.startswith("CONFIG_API_UNAVAILABLE:") for r in reasons)

    def test_cfg_api_missing_get_option(self, ded):
        rep, reasons = pf.check(ded, cfg=SimpleNamespace())
        assert any(r.startswith("CONFIG_API_UNAVAILABLE:") for r in reasons)

    def test_cfg_option_raises(self, ded):
        def boom(k):
            raise RuntimeError(f'Config key "{k}" not defined.')
        cfg = SimpleNamespace(get_option=boom, get_where_defined=lambda k: "x")
        assert any(r.startswith("CONFIG_API_UNAVAILABLE:RuntimeError") for r in pf.check(ded, cfg=cfg)[1])


class TestCheckRefuseDedicatedShape:
    @pytest.mark.parametrize("path,code", [
        ("relative/secrets.toml", "DEDICATED_NOT_ABS_TOML"),
        ("secrets.toml", "DEDICATED_NOT_ABS_TOML"),
        ("", "DEDICATED_NOT_ABS_TOML"),
        (None, "DEDICATED_NOT_ABS_TOML"),
        ("/abs/secrets.txt", "DEDICATED_NOT_ABS_TOML"),
        ("/abs/dir", "DEDICATED_NOT_ABS_TOML"),
        ("/abs with space/secrets.toml", "DEDICATED_PATH_HAS_WHITESPACE"),
        ("/abs/sec\trets.toml", "DEDICATED_PATH_HAS_WHITESPACE"),
        ("/abs/sec\nrets.toml", "DEDICATED_PATH_HAS_WHITESPACE"),
        ("/abs/sec\x00rets.toml", "DEDICATED_PATH_HAS_NUL"),
    ])
    def test_shape(self, path, code):
        files = [path] if isinstance(path, str) else ["/x.toml"]
        rep, reasons = run_check(path, files)
        assert code in reasons

    def test_bad_shape_never_opens_even_when_listed(self, tmp_path, monkeypatch):
        p = tmp_path.resolve() / "sec rets.toml"          # 含空白：形狀不合格就不開
        p.write_text("", encoding="utf-8")
        opened = []
        real_open = os.open
        monkeypatch.setattr(os, "open", lambda *a, **k: (opened.append(a[0]), real_open(*a, **k))[1])
        _, reasons = run_check(str(p), [str(p)])
        assert "DEDICATED_PATH_HAS_WHITESPACE" in reasons and opened == []


class TestCheckRefuseDedicatedFile:
    def _r(self, ded, files=None):
        return run_check(ded, [ded] if files is None else files)[1]

    def test_symlink_final_component(self, ded, tmp_path):
        link = tmp_path.resolve() / "link.toml"
        os.symlink(ded, link)
        assert "DEDICATED_IS_SYMLINK" in self._r(str(link))

    def test_symlink_dangling(self, tmp_path):
        link = tmp_path.resolve() / "dangling.toml"
        os.symlink(tmp_path / "nowhere.toml", link)
        assert "DEDICATED_IS_SYMLINK" in self._r(str(link))

    def test_symlinked_parent_dir_is_not_canonical(self, ded, tmp_path):
        real_dir = os.path.dirname(ded)
        alias = tmp_path.resolve() / "alias"
        os.symlink(real_dir, alias)
        assert "DEDICATED_PATH_NOT_CANONICAL" in self._r(str(alias / "secrets.toml"))

    def test_dotdot_not_canonical(self, ded):
        p = os.path.join(os.path.dirname(ded), "..", "ded", "secrets.toml")
        assert "DEDICATED_PATH_NOT_CANONICAL" in self._r(p)

    def test_not_found(self, tmp_path):
        assert "DEDICATED_NOT_FOUND" in self._r(str(tmp_path.resolve() / "no.toml"))

    def test_directory_named_toml(self, tmp_path):
        d = tmp_path.resolve() / "dir.toml"
        d.mkdir()
        assert "DEDICATED_NOT_REGULAR_FILE" in self._r(str(d))

    def test_fifo_does_not_hang(self, tmp_path):
        p = tmp_path.resolve() / "fifo.toml"
        os.mkfifo(p)
        assert "DEDICATED_NOT_REGULAR_FILE" in self._r(str(p))

    def test_unreadable(self, ded, monkeypatch):
        def deny(*a, **k):
            raise PermissionError(13, "denied")
        monkeypatch.setattr(os, "open", deny)
        assert "DEDICATED_UNREADABLE" in self._r(ded)

    def test_other_oserror(self, ded, monkeypatch):
        def bad(*a, **k):
            raise OSError(24, "too many open files")
        monkeypatch.setattr(os, "open", bad)
        assert any(r.startswith("DEDICATED_OPEN_FAILED:") for r in self._r(ded))

    def test_too_large(self, ded):
        put(ded, b"#" * (pf.MAX_DEDICATED_BYTES + 10))
        assert "DEDICATED_TOO_LARGE_NOT_EMPTY" in self._r(ded)

    @pytest.mark.parametrize("content", [b"\xff\xfe\x00bad", b"this is = = not toml", b"[unterminated", b"a = \n"])
    def test_unparseable(self, ded, content):
        put(ded, content)
        assert any(r.startswith("DEDICATED_UNPARSEABLE:") for r in self._r(ded))

    @pytest.mark.parametrize("content", [
        'FINMIND_TOKEN = "x"\n', "N = 12345\n", "F = 1.5\n", "b = true\n", 'k = ""\n', "[t]\n", "[t]\nx = 1\n",
        "L = [1,2]\n", "x.y = 1\n",
    ])
    def test_not_empty(self, ded, content):
        put(ded, content)
        rep, reasons = run_check(ded, [ded])
        assert "DEDICATED_FILE_NOT_EMPTY" in reasons and rep["dedicated_top_level_key_count"] >= 1

    def test_tomllib_missing_fails_closed(self, ded, monkeypatch):
        monkeypatch.setitem(sys.modules, "tomllib", None)       # import tomllib → ImportError（模擬 Python < 3.11）
        assert "TOMLLIB_UNAVAILABLE" in self._r(ded)


class TestCheckWritable:
    """專用檔可寫判定：fstat 權限位（任一 S_IWUSR|S_IWGRP|S_IWOTH），不是 os.access。"""

    @pytest.mark.parametrize("mode", [0o400, 0o440, 0o444, 0o404])
    def test_no_write_bit_allowed(self, ded, mode):
        os.chmod(ded, mode)
        assert run_check(ded, [ded])[1] == []

    def test_mode_0000_depends_on_euid(self, ded):
        """無任何權限位：root 可開 → ALLOW；非 root 無法開 → REFUSE（不可讀），且不是「可寫」。兩種身分都明確斷言。"""
        os.chmod(ded, 0o000)
        rep, reasons = run_check(ded, [ded])
        if os.geteuid() == 0:
            assert reasons == []
        else:
            assert reasons == ["DEDICATED_UNREADABLE"] and rep["dedicated_mode_octal"] == "0o0"

    def test_mode_0200_refused_for_every_identity_and_reports_writable(self, ded):
        """只有 owner 寫入位：兩種身分都必須拒絕且含 DEDICATED_FILE_WRITABLE（非 root 另含 UNREADABLE——開檔前先 lstat 才報得出可寫）。"""
        os.chmod(ded, 0o200)
        rep, reasons = run_check(ded, [ded])
        assert "DEDICATED_FILE_WRITABLE" in reasons and rep["dedicated_mode_octal"] == oct(0o200)
        if os.geteuid() == 0:
            assert reasons == ["DEDICATED_FILE_WRITABLE"]
        else:
            assert set(reasons) == {"DEDICATED_FILE_WRITABLE", "DEDICATED_UNREADABLE"}

    @pytest.mark.parametrize("mode", [0o600, 0o644, 0o660, 0o666, 0o420, 0o402, 0o640, 0o604, 0o755])
    def test_any_write_bit_refused(self, ded, mode):
        os.chmod(ded, mode)
        rep, reasons = run_check(ded, [ded])
        assert "DEDICATED_FILE_WRITABLE" in reasons and rep["dedicated_mode_octal"] == oct(mode)

    def test_writable_reported_even_when_open_fails(self, ded, monkeypatch):
        """身分無關的版本：把 os.open 換成 PermissionError，模擬非 root 開不了 0200 檔；可寫原因仍須來自開檔前的 lstat。"""
        os.chmod(ded, 0o200)
        def deny(*a, **k):
            raise PermissionError(13, "denied")
        monkeypatch.setattr(os, "open", deny)
        assert set(run_check(ded, [ded])[1]) == {"DEDICATED_FILE_WRITABLE", "DEDICATED_UNREADABLE"}

    def test_fstat_recheck_catches_mode_change_after_lstat(self, ded, monkeypatch):
        """lstat 當下無寫入位、但開檔後 fstat 看到寫入位（lstat 與 open 之間被 chmod）→ 複核仍須拒絕。"""
        os.chmod(ded, 0o644)
        real_lstat = os.lstat
        def masked(p, *a, **k):
            st = real_lstat(p, *a, **k)
            return os.stat_result((st.st_mode & ~0o222,) + tuple(st)[1:])
        monkeypatch.setattr(os, "lstat", masked)
        assert "DEDICATED_FILE_WRITABLE" in run_check(ded, [ded])[1]

    def test_swap_between_lstat_and_open_refused(self, ded, tmp_path, monkeypatch):
        """lstat 與 open 之間專用檔被換成另一個 inode → 無法證明 → 拒絕。"""
        other = tmp_path.resolve() / "other.toml"
        other.write_bytes(b"")
        os.chmod(other, 0o400)
        real_open = os.open
        def swapped(p, *a, **k):
            return real_open(str(other), *a, **k)
        monkeypatch.setattr(os, "open", swapped)
        assert "DEDICATED_CHANGED_DURING_CHECK" in run_check(ded, [ded])[1]

    def test_does_not_use_os_access(self, ded, monkeypatch):
        """root 下 os.access(W_OK) 對 0400 檔仍為 True：就算它回 True（或回 False），判定也只看權限位。"""
        monkeypatch.setattr(os, "access", lambda *a, **k: True)
        assert run_check(ded, [ded])[1] == []                       # 0400：access 假裝可寫也不影響
        os.chmod(ded, 0o644)
        monkeypatch.setattr(os, "access", lambda *a, **k: False)
        assert "DEDICATED_FILE_WRITABLE" in run_check(ded, [ded])[1]  # 0644：access 假裝不可寫也照拒

    def test_other_reasons_still_reported_with_writable(self, ded):
        put(ded, 'a = 1\n', 0o644)
        reasons = run_check(ded, [ded])[1]
        assert {"DEDICATED_FILE_WRITABLE", "DEDICATED_FILE_NOT_EMPTY"} <= set(reasons)

    def test_nv_codes_and_docstring_state_owner_chmod_limitation(self):
        assert "WRITE_BIT_CHECK_DOES_NOT_STOP_OWNER_CHMOD_THEN_EDIT" in pf.NV_CODES
        assert "chmod" in pf.__doc__ and "不防運行中覆蓋" in pf.__doc__


class TestCheckLoopback:
    @pytest.mark.parametrize("addr", ["127.0.0.1", "localhost", "::1"])
    def test_loopback_allowed(self, ded, addr):
        rep, reasons = pf.check(ded, cfg=cfg_of([ded], addr=addr))
        assert reasons == [] and rep["server_address"] == addr

    @pytest.mark.parametrize("addr", [None, "", " ", "0.0.0.0", "::", "[::1]", "192.168.1.5", "10.0.0.1", "example.com", "localhost ",
                                      " 127.0.0.1", "127.0.0.1 ", "127.0.0.1\n", "LOCALHOST", "Localhost", "127.0.0.2", "127.0.0.1:8501",
                                      "::1 ", 127, ["127.0.0.1"], ("127.0.0.1",), b"127.0.0.1"])
    def test_non_loopback_refused(self, ded, addr):
        assert "SERVER_ADDRESS_NOT_LOOPBACK" in pf.check(ded, cfg=cfg_of([ded], addr=addr))[1]

    def test_str_subclass_refused(self, ded):
        class S(str):
            pass
        assert "SERVER_ADDRESS_NOT_LOOPBACK" in pf.check(ded, cfg=cfg_of([ded], addr=S("127.0.0.1")))[1]

    def test_get_option_server_address_raises_fails_closed(self, ded):
        def opt(k):
            if k == "server.address":
                raise RuntimeError("boom")
            return [ded]
        rep, reasons = pf.check(ded, cfg=SimpleNamespace(get_option=opt, get_where_defined=lambda k: "x"))
        assert any(r.startswith("CONFIG_API_UNAVAILABLE:RuntimeError") for r in reasons)

    def test_loopback_reason_reported_even_if_secrets_list_is_bad(self, ded):
        reasons = pf.check(ded, cfg=cfg_of(None, addr="0.0.0.0"))[1]
        assert {"SERVER_ADDRESS_NOT_LOOPBACK", "EFFECTIVE_LIST_NOT_A_NONEMPTY_STR_LIST"} <= set(reasons)

    def test_whitelist_is_exactly_the_l3_literals(self):
        assert pf.LOOPBACK_ADDRESSES == ("127.0.0.1", "localhost", "::1")


class TestPrivacy:
    def _record_opens(self, monkeypatch):
        opened = []
        real_os_open, real_builtin_open = os.open, builtins.open
        monkeypatch.setattr(os, "open", lambda p, *a, **k: (opened.append(os.fspath(p)), real_os_open(p, *a, **k))[1])
        monkeypatch.setattr(builtins, "open", lambda p, *a, **k: (opened.append(os.fspath(p)), real_builtin_open(p, *a, **k))[1])
        return opened

    def test_only_dedicated_is_opened_on_allow(self, ded, tmp_path, monkeypatch):
        decoy = tmp_path.resolve() / "decoy" / "secrets.toml"
        decoy.parent.mkdir()
        decoy.write_text(f'FINMIND_TOKEN = "{SENTINEL}"\n', encoding="utf-8")
        opened = self._record_opens(monkeypatch)
        rep, reasons = run_check(ded, [ded])
        assert reasons == [] and opened == [ded]                  # 恰好開啟專用檔一次
        assert SENTINEL not in json.dumps(rep)

    def test_other_files_never_opened_on_refuse(self, ded, tmp_path, monkeypatch):
        decoy = tmp_path.resolve() / "decoy" / "secrets.toml"
        decoy.parent.mkdir()
        decoy.write_text(f'FINMIND_TOKEN = "{SENTINEL}"\n', encoding="utf-8")
        opened = self._record_opens(monkeypatch)
        for files in ([str(decoy)], [ded, str(decoy)], [str(decoy), ded], (str(decoy),)):
            rep, reasons = run_check(ded, files)
            assert "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED" in reasons
            assert SENTINEL not in json.dumps(rep)
        assert opened == []                                       # 有效清單不等於專用檔 → 連專用檔都不開，更不會碰 decoy

    def test_token_like_entry_is_redacted_not_echoed(self, ded):
        rep, _ = run_check(ded, [SENTINEL, ded])
        assert SENTINEL not in json.dumps(rep) and rep["effective_secrets_files"][0].startswith("<redacted")

    def test_file_content_and_keys_never_in_report(self, ded):
        put(ded, f'{SENTINEL}_KEY = "{SENTINEL}_VAL"\n')
        rep, reasons = run_check(ded, [ded])
        assert "DEDICATED_FILE_NOT_EMPTY" in reasons and SENTINEL not in json.dumps(rep)

    def test_parse_error_message_never_in_report(self, ded):
        put(ded, f'x = "{SENTINEL}" garbage\n')
        rep, reasons = run_check(ded, [ded])
        assert any(r.startswith("DEDICATED_UNPARSEABLE:") for r in reasons) and SENTINEL not in json.dumps((rep, reasons))


class TestStaticShape:
    SRC = PF_PATH.read_text(encoding="utf-8")

    def test_no_private_streamlit_api_or_no_promote_in_code(self):
        tree = ast.parse(self.SRC)
        doc_nodes = {id(n.body[0].value) for n in ast.walk(tree)
                     if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                     and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        idents = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Name):
                idents.add(n.id)
            elif isinstance(n, ast.Attribute):
                idents.add(n.attr)
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc_nodes:
                idents.add(n.value)
            elif isinstance(n, (ast.FunctionDef, ast.arg)):
                idents.add(getattr(n, "name", None) or n.arg)
        bad = [i for i in idents if any(k in str(i) for k in ("_maybe_set_environment_variable", "no-promote", "no_promote", "secrets_singleton", "Secrets"))]
        assert bad == [], bad                                  # 程式碼（非 docstring）不得依賴私有 API；docstring 可以說明「已移除」

    def test_only_one_function_opens_files(self):
        tree = ast.parse(self.SRC)
        sites = []
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]:
            for c in [x for x in ast.walk(fn) if isinstance(x, ast.Call)]:
                if ast.unparse(c.func) in {"open", "os.open", "io.open", "os.fdopen", "Path.open", "pathlib.Path.open"} \
                        or (isinstance(c.func, ast.Attribute) and c.func.attr in {"read_text", "read_bytes", "open"}):
                    sites.append(fn.name)
        top_level = [c for c in tree.body if isinstance(c, ast.Expr) and isinstance(c.value, ast.Call)]
        assert sites == ["_inspect_dedicated"] and not top_level, (sites, top_level)   # 唯一開檔點；tomllib.loads 只吃已讀入的 bytes

    def test_no_network_or_subprocess_imports(self):
        tree = ast.parse(self.SRC)
        mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert not (mods & {"requests", "urllib", "http", "socket", "subprocess", "httpx", "aiohttp"}), mods


class TestMainArgParsing:
    def _refuse(self, argv, capsys):
        with pytest.raises(SystemExit) as ei:
            pf.main(argv)
        assert ei.value.code == 3
        err = capsys.readouterr().err
        lines = [ln for ln in err.splitlines() if ln.startswith("PREFLIGHT ")]
        assert len(lines) == 1
        return json.loads(lines[0][len("PREFLIGHT "):])

    def test_missing_separator(self, capsys):
        assert "MISSING_ARGS_SEPARATOR" in self._refuse(["--dedicated", "/x.toml", "run", "a.py"], capsys)["reasons"]

    def test_missing_dedicated(self, capsys):
        assert "USAGE_ERROR" in self._refuse(["--", "run", "a.py"], capsys)["reasons"]

    def test_unknown_option_no_promote_rejected(self, capsys):
        assert "USAGE_ERROR" in self._refuse(["--dedicated", "/x.toml", "--no-promote", "--", "run", "a.py"], capsys)["reasons"]

    def test_abbrev_not_allowed(self, capsys):
        assert "USAGE_ERROR" in self._refuse(["--ded", "/x.toml", "--", "run", "a.py"], capsys)["reasons"]

    @pytest.mark.parametrize("rest", [["config", "show"], ["hello"], [], ["--log_level", "debug", "run", "a.py"], ["cache", "clear"], ["RUN", "a.py"]])
    def test_only_run_subcommand(self, rest, capsys):
        assert "ONLY_RUN_SUBCOMMAND_SUPPORTED" in self._refuse(["--dedicated", "/x.toml", "--"] + rest, capsys)["reasons"]


# ═════════════════════════════ 整合：真 streamlit + stub 的 bootstrap.run ═════════════════════════════

DRIVER = r'''
import atexit, importlib.util, json, os, sys
EV = {"opened": [], "sockets": []}
def _hook(ev, args):
    try:
        if ev == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            EV["opened"].append(os.fsdecode(args[0]))
        elif ev.startswith("socket."):
            EV["sockets"].append(ev)
    except Exception:
        pass
sys.addaudithook(_hook)
ST = {"real_run_called": False, "real_asgi_called": False, "probe": None, "argv_at_run": None, "script_args": None}
def _final():
    sys.stdout.write("DRIVER_JSON " + json.dumps({**EV, **ST}) + "\n")
    sys.stdout.flush()
atexit.register(_final)
import streamlit
from streamlit.web import bootstrap
def stub_run(*a, **k):
    ST["real_run_called"] = True
    ST["argv_at_run"] = list(sys.argv)
    ST["script_args"] = list(a[2]) if len(a) > 2 else None
    if os.environ.get("PF_PROBE"):
        from streamlit.runtime.secrets import secrets_singleton
        ST["probe"] = {"n_keys": len(secrets_singleton.to_dict()), "sentinel_in_environ": os.environ.get("PF_SENTINEL_KEY"),
                       "token_in_environ": os.environ.get("FINMIND_TOKEN")}
    sys.exit(0)
def stub_asgi(*a, **k):
    ST["real_asgi_called"] = True
    sys.exit(0)
bootstrap.run = stub_run
bootstrap.run_asgi_app = stub_asgi
mode, rest = sys.argv[1], sys.argv[2:]
if mode == "preflight":
    spec = importlib.util.spec_from_file_location("pf_mod", os.environ["PF_PATH"])
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.main(rest)
else:
    from streamlit.web import cli
    sys.argv = ["streamlit"] + rest
    cli.main()
'''


class Env:
    """一組隔離的假環境：HOME／cwd／主腳本目錄各放一個含哨兵的 decoy secrets（預設三層），以及專用空檔。"""

    def __init__(self, root: Path):
        r = root.resolve()
        self.root = r
        self.home, self.cwd, self.proj = r / "home", r / "cwd", r / "proj"
        self.decoys = []
        for d in (self.home, self.cwd, self.proj):
            (d / ".streamlit").mkdir(parents=True)
            f = d / ".streamlit" / "secrets.toml"
            f.write_text(f'PF_SENTINEL_KEY = "{SENTINEL}-{d.name}"\nFINMIND_TOKEN = "{SENTINEL}-tok-{d.name}"\n', encoding="utf-8")
            self.decoys.append(str(f))
        self.app = self.proj / "app.py"
        self.app.write_text("print('x')\n", encoding="utf-8")
        self.ded = r / "ded" / "secrets.toml"
        self.ded.parent.mkdir()
        self.ded.write_bytes(b"")
        os.chmod(self.ded, 0o400)
        self.ded2 = r / "ded2" / "secrets.toml"
        self.ded2.parent.mkdir()
        self.ded2.write_bytes(b"")
        self.driver = r / "driver.py"
        self.driver.write_text(DRIVER, encoding="utf-8")
        self.base_env = {k: v for k, v in os.environ.items() if not k.startswith(("STREAMLIT_", "FINMIND", "UI2_", "PF_"))}
        self.base_env.update({"HOME": str(self.home), "PF_PATH": str(PF_PATH), "PF_PROBE": "1", "PYTHONDONTWRITEBYTECODE": "1",
                              "STREAMLIT_SERVER_HEADLESS": "true", "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"})

    def run(self, mode, args, extra_env=None):
        env = dict(self.base_env)
        env.update(extra_env or {})
        p = subprocess.run([sys.executable, str(self.driver), mode, *args], cwd=self.cwd, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=120)
        lines = [ln for ln in p.stderr.splitlines() if ln.startswith("PREFLIGHT ")]
        drv = [json.loads(ln[len("DRIVER_JSON "):]) for ln in p.stdout.splitlines() if ln.startswith("DRIVER_JSON ")]
        assert len(drv) == 1, (p.returncode, p.stdout[-500:], p.stderr[-800:])
        return SimpleNamespace(rc=p.returncode, out=p.stdout, err=p.stderr, lines=lines, drv=drv[0],
                               pf=(json.loads(lines[0][len("PREFLIGHT "):]) if lines else None))

    def put_ded(self, data, mode=0o400):
        put(self.ded, data, mode)

    def pre(self, *a, extra_env=None, ded=None, addr="127.0.0.1"):
        """預檢模式：`--dedicated <ded>` + `--` + streamlit 參數。`run` 之後預設補 `--server.address 127.0.0.1`
        （預檢要求明示 loopback）；`addr=None` 不補（由 env／config 提供或刻意不設）；`addr="<值>"` 以旗標帶該值。"""
        d = str(ded or self.ded)
        inject = "--inject" in a
        rest = [x for x in a if x != "--inject"]
        if rest[:1] == ["run"] and addr is not None:
            rest = rest[:1] + ["--server.address", addr] + rest[1:]
        return self.run("preflight", ["--dedicated", d] + (["--inject"] if inject else []) + ["--"] + rest, extra_env)


@pytest.fixture()
def E(tmp_path):
    return Env(tmp_path)


def _clean_output(E, r):
    """所有情形共同不變量：單行 JSON、沒有哨兵、沒有 socket、decoy 絕不被開啟。"""
    assert len(r.lines) == 1 and "\n" not in r.lines[0]
    assert SENTINEL not in r.out and SENTINEL not in r.err
    assert r.drv["sockets"] == [], r.drv["sockets"]
    opened = set(r.drv["opened"])
    for d in E.decoys + [str(E.ded2)]:
        assert d not in opened, d
    sec = {o for o in opened if o.endswith("secrets.toml")}
    assert sec <= {str(E.ded)}, sec


class TestIntegrationAllow:
    def _allow(self, E, r):
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"], r.drv["real_asgi_called"]) == (0, "ALLOW", True, False), (r.rc, r.err[-600:])
        assert r.pf["reasons"] == [] and r.pf["scope"] == "startup_only" and "STARTUP_ONLY_NOT_RUNTIME_PROTECTION" in r.pf["nv"]
        # Streamlit 隨後真的只用專用檔：decoy 的哨兵沒被提升、secrets 為空
        assert r.drv["probe"] == {"n_keys": 0, "sentinel_in_environ": None, "token_in_environ": None}, r.drv["probe"]

    def test_inject(self, E):
        self._allow(E, E.pre("--inject", "run", str(E.app)))

    def test_explicit_flag_single_dedicated(self, E):
        self._allow(E, E.pre("run", "--secrets.files", str(E.ded), str(E.app)))

    def test_explicit_flag_equals_form(self, E):
        self._allow(E, E.pre(f"run", f"--secrets.files={E.ded}", str(E.app)))

    def test_env_single_dedicated(self, E):
        self._allow(E, E.pre("run", str(E.app), extra_env={"STREAMLIT_SECRETS_FILES": str(E.ded)}))

    @pytest.mark.parametrize("bad_env", ['["/nope.toml"]', "a.toml,b.toml", "STALE", ""])
    def test_inject_overrides_wrong_env(self, E, bad_env):
        self._allow(E, E.pre("--inject", "run", str(E.app), extra_env={"STREAMLIT_SECRETS_FILES": bad_env}))

    def test_cwd_outside_repo_and_project_config_single_dedicated(self, E):
        (E.cwd / ".streamlit" / "config.toml").write_text(f'[secrets]\nfiles = ["{E.ded}"]\n', encoding="utf-8")
        self._allow(E, E.pre("run", str(E.app)))

    def test_user_config_single_dedicated(self, E):
        (E.home / ".streamlit" / "config.toml").write_text(f'[secrets]\nfiles = ["{E.ded}"]\n', encoding="utf-8")
        self._allow(E, E.pre("run", str(E.app)))

    def test_script_args_and_separator_preserved(self, E):
        r = E.pre("--inject", "run", str(E.app), "--", "--foo", "bar")
        self._allow(E, r)
        assert r.drv["argv_at_run"][1:] == ["run", "--secrets.files", str(E.ded), "--server.address", "127.0.0.1", str(E.app), "--", "--foo", "bar"]
        assert r.drv["script_args"] == ["--foo", "bar"]

    def test_comment_only_dedicated_is_allowed(self, E):
        E.put_ded("# nothing here\n")
        self._allow(E, E.pre("--inject", "run", str(E.app)))


class TestIntegrationRefuse:
    def _refuse(self, E, r, *codes):
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"], r.drv["real_asgi_called"]) == (3, "REFUSE", False, False), (r.rc, r.err[-600:])
        for c in codes:
            assert any(x == c or x.startswith(c) for x in r.pf["reasons"]), (c, r.pf["reasons"])

    def test_default_no_flag_no_env_decoys_present(self, E):
        self._refuse(E, E.pre("run", str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    @pytest.mark.parametrize("val", [
        '["{ded}"]',                    # JSON list（被 Streamlit 靜默忽略並退回預設）
        "{ded},{ded2}",                  # 逗號
        "{ded} {ded2}",                  # 兩項
        "{ded}x",                        # 打錯檔名
        "{ded2}",                        # 另一個空檔（不是宣告的專用檔）
        "",                              # 空字串
        "/nonexistent/secrets.toml",     # 指向不存在
        "{decoy}",                       # 指向含哨兵的 decoy
    ])
    def test_env_variants(self, E, val):
        v = val.format(ded=E.ded, ded2=E.ded2, decoy=E.decoys[0])
        self._refuse(E, E.pre("run", str(E.app), extra_env={"STREAMLIT_SECRETS_FILES": v}), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_env_typo_name_silently_ignored_by_streamlit_but_refused_here(self, E):
        self._refuse(E, E.pre("run", str(E.app), extra_env={"STREAMLIT_SECRET_FILES": str(E.ded)}), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_inject_plus_second_flag_other_file(self, E):
        self._refuse(E, E.pre("--inject", "run", "--secrets.files", str(E.ded2), str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_inject_plus_second_flag_decoy(self, E):
        self._refuse(E, E.pre("--inject", "run", "--secrets.files", E.decoys[0], str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_inject_plus_second_flag_same_file(self, E):
        self._refuse(E, E.pre("--inject", "run", "--secrets.files", str(E.ded), str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_flag_twice_without_inject(self, E):
        self._refuse(E, E.pre("run", "--secrets.files", str(E.ded), "--secrets.files", str(E.ded2), str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    def test_project_config_lists_two(self, E):
        (E.cwd / ".streamlit" / "config.toml").write_text(f'[secrets]\nfiles = ["{E.ded}", "{E.decoys[0]}"]\n', encoding="utf-8")
        self._refuse(E, E.pre("run", str(E.app)), "EFFECTIVE_LIST_NOT_EXACTLY_DEDICATED")

    @pytest.mark.parametrize("rest", [["config", "show"], ["hello"], ["cache", "clear"], ["--log_level", "debug", "run", "{app}"]])
    def test_non_run_subcommand(self, E, rest):
        rest = [x.format(app=E.app) for x in rest]
        r = E.pre(*rest)
        _clean_output(E, r)
        assert (r.rc, r.drv["real_run_called"]) == (3, False) and "ONLY_RUN_SUBCOMMAND_SUPPORTED" in r.pf["reasons"]

    def test_st_app_asgi_path(self, E):
        asgi = E.proj / "asgi_app.py"
        asgi.write_text('from streamlit.starlette import App\napp = App("app.py")\n', encoding="utf-8")
        r = E.pre("--inject", "run", str(asgi))
        _clean_output(E, r)
        assert (r.rc, r.drv["real_run_called"], r.drv["real_asgi_called"]) == (3, False, False), (r.rc, r.err[-600:])
        assert "UNSUPPORTED_START_PATH:run_asgi_app" in r.pf["reasons"]

    # ── 專用檔本身的問題（有效清單已恰為專用檔，但檔案不合格）──
    def test_dedicated_symlink(self, E):
        link = E.root / "link.toml"
        os.symlink(E.ded, link)
        self._refuse(E, E.pre("--inject", "run", str(E.app), ded=link), "DEDICATED_IS_SYMLINK")

    def test_dedicated_missing(self, E):
        self._refuse(E, E.pre("--inject", "run", str(E.app), ded=E.root / "none.toml"), "DEDICATED_NOT_FOUND")

    def test_dedicated_directory(self, E):
        d = E.root / "d.toml"
        d.mkdir()
        self._refuse(E, E.pre("--inject", "run", str(E.app), ded=d), "DEDICATED_NOT_REGULAR_FILE")

    @pytest.mark.parametrize("content", ['FINMIND_TOKEN = "' + SENTINEL + '"\n', "[t]\n", "N = 1\n"])
    def test_dedicated_not_empty(self, E, content):
        E.put_ded(content)
        self._refuse(E, E.pre("--inject", "run", str(E.app)), "DEDICATED_FILE_NOT_EMPTY")

    def test_dedicated_unparseable(self, E):
        E.put_ded(f'x = "{SENTINEL}" nope\n')
        self._refuse(E, E.pre("--inject", "run", str(E.app)), "DEDICATED_UNPARSEABLE:")

    @pytest.mark.parametrize("path,code", [("relative/secrets.toml", "DEDICATED_NOT_ABS_TOML"), ("/tmp/abc.txt", "DEDICATED_NOT_ABS_TOML"),
                                           ("/tmp/with space/secrets.toml", "DEDICATED_PATH_HAS_WHITESPACE"), ("", "DEDICATED_NOT_ABS_TOML")])
    def test_dedicated_shape_via_cli(self, E, path, code):
        r = E.run("preflight", ["--dedicated", path, "--inject", "--", "run", str(E.app)])
        _clean_output(E, r)
        assert (r.rc, r.drv["real_run_called"]) == (3, False) and code in r.pf["reasons"]

    def test_missing_separator_and_no_promote_via_cli(self, E):
        for args, code in ((["--dedicated", str(E.ded), "run", str(E.app)], "MISSING_ARGS_SEPARATOR"),
                           (["--dedicated", str(E.ded), "--no-promote", "--", "run", str(E.app)], "USAGE_ERROR")):
            r = E.run("preflight", args)
            _clean_output(E, r)
            assert (r.rc, r.drv["real_run_called"]) == (3, False) and code in r.pf["reasons"]


class TestIntegrationWritable:
    @pytest.mark.parametrize("mode", [0o400, 0o440, 0o444])
    def test_no_write_bit_allowed(self, E, mode):
        os.chmod(E.ded, mode)
        r = E.pre("--inject", "run", str(E.app))
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"]) == (0, "ALLOW", True) and r.pf["dedicated_mode_octal"] == oct(mode)

    @pytest.mark.parametrize("mode", [0o600, 0o644, 0o200, 0o660, 0o666])
    def test_any_write_bit_refused(self, E, mode):
        os.chmod(E.ded, mode)
        r = E.pre("--inject", "run", str(E.app))
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"]) == (3, "REFUSE", False) and "DEDICATED_FILE_WRITABLE" in r.pf["reasons"]
        if mode == 0o200:                                    # 0200：root 可讀（僅可寫）；非 root 不可讀（可寫＋不可讀）——兩種身分各自明確斷言
            expected = {"DEDICATED_FILE_WRITABLE"} if os.geteuid() == 0 else {"DEDICATED_FILE_WRITABLE", "DEDICATED_UNREADABLE"}
            assert set(r.pf["reasons"]) == expected

    def test_mode_0000_depends_on_euid(self, E):
        os.chmod(E.ded, 0o000)
        r = E.pre("--inject", "run", str(E.app))
        _clean_output(E, r)
        if os.geteuid() == 0:                                # root 可開無權限位的檔 → ALLOW
            assert (r.rc, r.pf["decision"], r.drv["real_run_called"]) == (0, "ALLOW", True)
        else:                                                # 非 root 開不了 → REFUSE（不可讀；沒有寫入位故不報可寫）
            assert (r.rc, r.pf["decision"], r.drv["real_run_called"], r.pf["reasons"]) == (3, "REFUSE", False, ["DEDICATED_UNREADABLE"])


class TestIntegrationLoopback:
    """`server.address` 的三種來源（旗標／環境變數／config）：127.0.0.1 ALLOW；其餘（含未設）REFUSE。"""

    def _ok(self, E, r, addr):
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"]) == (0, "ALLOW", True), (r.rc, r.err[-500:])
        assert r.pf["server_address"] == addr

    def _no(self, E, r):
        _clean_output(E, r)
        assert (r.rc, r.pf["decision"], r.drv["real_run_called"]) == (3, "REFUSE", False), (r.rc, r.err[-500:])
        assert "SERVER_ADDRESS_NOT_LOOPBACK" in r.pf["reasons"]

    @pytest.mark.parametrize("addr", ["127.0.0.1", "localhost", "::1"])
    def test_flag_allowed(self, E, addr):
        self._ok(E, E.pre("--inject", "run", str(E.app), addr=addr), addr)

    @pytest.mark.parametrize("addr", ["127.0.0.1", "localhost", "::1"])
    def test_env_allowed(self, E, addr):
        self._ok(E, E.pre("--inject", "run", str(E.app), addr=None, extra_env={"STREAMLIT_SERVER_ADDRESS": addr}), addr)

    @pytest.mark.parametrize("addr", ["127.0.0.1", "localhost", "::1"])
    def test_config_allowed(self, E, addr):
        (E.cwd / ".streamlit" / "config.toml").write_text(f'[server]\naddress = "{addr}"\n', encoding="utf-8")
        self._ok(E, E.pre("--inject", "run", str(E.app), addr=None), addr)

    @pytest.mark.parametrize("addr", ["0.0.0.0", "", "::", "192.168.1.5", "example.com", "localhost ", " 127.0.0.1", "LOCALHOST", "127.0.0.1:8501"])
    def test_flag_refused(self, E, addr):
        self._no(E, E.pre("--inject", "run", str(E.app), addr=addr))

    @pytest.mark.parametrize("addr", ["0.0.0.0", "", "::", "192.168.1.5", "example.com", "localhost "])
    def test_env_refused(self, E, addr):
        self._no(E, E.pre("--inject", "run", str(E.app), addr=None, extra_env={"STREAMLIT_SERVER_ADDRESS": addr}))

    @pytest.mark.parametrize("addr", ["0.0.0.0", "::", "192.168.1.5", "example.com", "localhost "])
    def test_config_refused(self, E, addr):
        (E.cwd / ".streamlit" / "config.toml").write_text(f'[server]\naddress = "{addr}"\n', encoding="utf-8")
        self._no(E, E.pre("--inject", "run", str(E.app), addr=None))

    def test_unset_refused_even_though_streamlit_default_is_none(self, E):
        r = E.pre("--inject", "run", str(E.app), addr=None)
        self._no(E, r)
        assert r.pf["server_address"] is None

    def test_flag_overrides_env_and_config_in_effective_value(self, E):
        (E.cwd / ".streamlit" / "config.toml").write_text('[server]\naddress = "0.0.0.0"\n', encoding="utf-8")
        self._ok(E, E.pre("--inject", "run", str(E.app), addr="127.0.0.1", extra_env={"STREAMLIT_SERVER_ADDRESS": "0.0.0.0"}), "127.0.0.1")
        self._no(E, E.pre("--inject", "run", str(E.app), addr="0.0.0.0", extra_env={"STREAMLIT_SERVER_ADDRESS": "127.0.0.1"}))


class TestIntegrationProbeControl:
    """負對照：證明上面 ALLOW 的「decoy 哨兵沒被提升」不是探針失靈——不經預檢的預設啟動，哨兵確實會被 Streamlit 提升進 os.environ。"""

    def test_plain_default_start_does_promote_decoy(self, E):
        r = E.run("plain", ["run", str(E.app)])
        assert r.rc == 0 and r.drv["real_run_called"] and r.drv["probe"]["n_keys"] >= 2
        assert SENTINEL in (r.drv["probe"]["sentinel_in_environ"] or "") and r.lines == []

    def test_plain_flag_start_does_not(self, E):
        r = E.run("plain", ["run", "--secrets.files", str(E.ded), str(E.app)])
        assert r.drv["probe"] == {"n_keys": 0, "sentinel_in_environ": None, "token_in_environ": None}

    def test_plain_typo_env_name_silently_falls_back_to_default_layers(self, E):
        r = E.run("plain", ["run", str(E.app)], extra_env={"STREAMLIT_SECRET_FILES": str(E.ded)})   # 名稱打錯：Streamlit 不報錯、退回預設三層
        assert r.rc == 0 and SENTINEL in (r.drv["probe"]["sentinel_in_environ"] or "")


def test_dedicated_file_mode_is_reported(E):
    r = E.pre("--inject", "run", str(E.app))
    assert r.pf["dedicated_mode_octal"] == "0o400" and r.rc == 0       # 資訊欄位（可寫與否由 DEDICATED_FILE_WRITABLE 判定）
    assert stat.S_IMODE(os.stat(E.ded).st_mode) == 0o400
