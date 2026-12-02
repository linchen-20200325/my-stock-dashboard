"""L3 `src/services/stock_local_lookup_service.run_local_lookup` 的離線測試（P-M2g；GitHub #1199 R23.52～R23.58）。

全離線：用 pytest `tmp_path` 建立 **repo 外**的合成 CSV 目錄；環境／時間／repo_root／cwd 全由參數注入，不依賴真環境變數。
使用真的 L1 parser、L2 facts、L0 builder（不 mock 它們）；只有「spy」與「故障注入」包住真函式。
"""
from __future__ import annotations

import ast
import errno
import os
import re
import stat
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

import src.services.stock_local_lookup_service as svc
from shared.staleness import STALE_DAYS_DAILY, expected_latest_trading_day
from shared.ui2_contract.local_lookup_request import (
    OP_LIST,
    OP_QUERY,
    REASON_BAD_REQUEST,
    REASON_BIND_NOT_LOOPBACK,
    REASON_CODE_SET,
    REASON_DIR_INSIDE_REPO,
    REASON_DIR_INVALID,
    REASON_FILE_INVALID,
    REASON_FILE_NOT_REGULAR,
    REASON_FILE_TOO_LARGE,
    REASON_FILE_UNREADABLE,
    REASON_HOSTED_RUNTIME,
    REASON_HOST_NOT_LOOPBACK,
    REASON_NOT_ENABLED,
    REASON_NO_REQUEST_CONTEXT,
    REASON_PARSE_FAILED,
    REASON_PROXY_HEADERS_PRESENT,
    LocalLookupRequest,
    LocalProof,
)
from shared.ui2_contract.local_lookup_result import TEXT_MISSING
from shared.ui2_contract.quote_view import QuoteViewState
from src.data.stock.stock_local_ohlcv import MAX_FILE_BYTES

ROOT = Path(__file__).resolve().parent.parent
SVC_PATH = ROOT / "src" / "services" / "stock_local_lookup_service.py"
ENV = svc.ENV_LOCAL_OHLCV_DIR
NOW = datetime(2026, 7, 1, 2, 0, tzinfo=timezone.utc)          # 台北 2026-07-01（週三）10:00
TODAY_TPE = date(2026, 7, 1)
END = date(2026, 6, 30)                                          # 預設 CSV 末列日期（距今 1 天）


# ── 小工具 ──────────────────────────────────────────────────────────────
def _csv(symbol: str = "0050", n: int = 30, end: date = END, volume_last: float | None = None,
         extra_header: str = "", extra_cell: str = "", volume_all: str | None = None) -> bytes:
    """合成日K：第 i 列（0 起）open=100+i、high=102+i、low=99+i、close=101+i、volume=1000+i；末列日期＝end。"""
    lines = ["stock_id,date,open,high,low,close,volume" + extra_header]
    for i in range(n):
        d = end - timedelta(days=(n - 1 - i))
        vol = 1000 + i if (volume_last is None or i < n - 1) else volume_last
        vol_text = volume_all if volume_all is not None else str(vol)
        lines.append(f"{symbol},{d.isoformat()},{100 + i},{102 + i},{99 + i},{101 + i},{vol_text}" + extra_cell)
    return ("\n".join(lines) + "\n").encode("utf-8")


def _proof(bind="127.0.0.1", present=True, host="localhost", proxies=()) -> LocalProof:
    if not present:
        return LocalProof(bind_address=bind, headers_present=False, request_host=None, proxy_header_names=())
    return LocalProof(bind_address=bind, headers_present=True, request_host=host, proxy_header_names=proxies)


def _list(proof=None) -> LocalLookupRequest:
    return LocalLookupRequest(op=OP_LIST, proof=proof or _proof())


def _query(filename="a.csv", symbol="0050", proof=None) -> LocalLookupRequest:
    return LocalLookupRequest(op=OP_QUERY, proof=proof or _proof(), symbol=symbol, filename=filename)


@pytest.fixture
def world(tmp_path):
    """data（受控目錄）、repo、cwd、outside 皆為 tmp_path 下互不相關的兄弟目錄。"""
    w = {k: tmp_path / k for k in ("data", "repo", "cwd", "outside")}
    for p in w.values():
        p.mkdir()
    w["tmp"] = tmp_path
    return w


def _run(world, request, *, environ=None, now=NOW, repo_root="__default__", cwd="__default__"):
    env = {ENV: str(world["data"])} if environ is None else environ
    return svc.run_local_lookup(
        request, environ=env, now=now,
        repo_root=world["repo"] if repo_root == "__default__" else repo_root,
        cwd=world["cwd"] if cwd == "__default__" else cwd)


def _put(world, name="a.csv", data: bytes | None = None):
    (world["data"] / name).write_bytes(_csv() if data is None else data)


def _within(seconds, fn, *args, unblock=None, **kw):
    """在 daemon thread 內執行，逾時就解除阻塞並讓測試**可見地失敗**（而不是掛住整個套件）。"""
    box: dict = {}

    def target():
        try:
            box["r"] = fn(*args, **kw)
        except BaseException as e:                     # noqa: BLE001 — 回傳給主執行緒重拋
            box["e"] = e

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(seconds)
    if t.is_alive():
        if unblock is not None:
            unblock()
            t.join(2)
        pytest.fail(f"run_local_lookup 在 {seconds}s 內沒有返回（疑似阻塞在 FIFO open）")
    if "e" in box:
        raise box["e"]
    return box["r"]


def _unblock_fifo(path):
    def go():
        try:
            fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
            os.close(fd)
        except OSError:
            pass
    return go


class _TargetFstat:
    """只對「被測程式自己開出的目標 fd」注入 `os.fstat` 行為；其餘 fd（含 pytest 自己的）一律轉發真函式。

    背景（MF-2）：pytest 9.2 內部會呼叫 `os.fstat`；舊測試用 `monkeypatch.setattr(svc.os, "fstat", …)` 全域替換，
    注入的 OSError／謊報會打到 pytest 自己。做法：包住 `os.open`（記錄回傳 fd；`kind`＝"dir" 取 O_DIRECTORY 開的、
    "file" 取其餘）與 `os.close`（目標 fd 一關閉就移出，避免 fd 號碼被重用後誤注入），`os.fstat` 只對目標 fd 呼叫 `inject`。
    `opened`／`closed` 記錄**所有**經此包裝的 open／close（供 fd 洩漏斷言）；`hits` 記錄注入次數（證明注入真的發生）。"""

    def __init__(self, monkeypatch, kind: str, inject):
        assert kind in ("dir", "file")
        self.opened: list[int] = []
        self.closed: list[int] = []
        self.hits: list[int] = []
        self._targets: set[int] = set()
        real_open, real_close, real_fstat = os.open, os.close, os.fstat
        want_dir = kind == "dir"

        def o(path, flags, *a, **k):
            fd = real_open(path, flags, *a, **k)
            self.opened.append(fd)
            if bool(flags & getattr(os, "O_DIRECTORY", 0)) == want_dir:
                self._targets.add(fd)
            return fd

        def c(fd):
            self._targets.discard(fd)
            self.closed.append(fd)
            return real_close(fd)

        def fs(fd):
            st = real_fstat(fd)
            if fd in self._targets:
                self.hits.append(fd)
                return inject(fd, st)
            return st

        monkeypatch.setattr(svc.os, "open", o)
        monkeypatch.setattr(svc.os, "close", c)
        monkeypatch.setattr(svc.os, "fstat", fs)


def _raise_eio(fd, st):
    raise OSError(errno.EIO, "SECRET")


def _all_text(resp) -> str:
    """回應的所有可見面：repr＋每個欄位＋vm 的 repr。"""
    parts = [repr(resp), str(resp.reason_code), repr(resp.filenames), repr(resp.vm)]
    return "\n".join(parts)


# ═══ 1. 證明矩陣 ═══════════════════════════════════════════════════════
class TestProofMatrix:
    def test_all_conditions_hold_query_and_list(self, world):
        _put(world)
        assert _run(world, _list()).ok is True
        assert _run(world, _query()).ok is True

    @pytest.mark.parametrize("bind", ["127.0.0.1", "localhost", "::1"])
    def test_bind_loopback_accepted(self, world, bind):
        assert _run(world, _list(_proof(bind=bind))).ok is True

    @pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
    def test_host_loopback_accepted(self, world, host):
        assert _run(world, _list(_proof(host=host))).ok is True

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("bind", [None, "", "0.0.0.0", "192.168.1.5", "example.com", "LOCALHOST",
                                      "127.0.0.2", "::", "127.0.0.1 ", "localhost.evil.com", "127"])
    def test_bind_not_loopback(self, world, op_req, bind):
        _put(world)
        r = _run(world, op_req(proof=_proof(bind=bind)))
        assert (r.ok, r.reason_code) == (False, REASON_BIND_NOT_LOOPBACK)

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_no_request_context(self, world, op_req):
        _put(world)
        r = _run(world, op_req(proof=_proof(present=False)))
        assert r.reason_code == REASON_NO_REQUEST_CONTEXT

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("host", [None, "example.com", "192.168.1.5", "::1:8501", "127.0.0.2", "0.0.0.0",
                                      "localhost.evil.com", "my-nas"])
    def test_host_not_loopback(self, world, op_req, host):
        _put(world)
        r = _run(world, op_req(proof=_proof(host=host)))
        assert r.reason_code == REASON_HOST_NOT_LOOPBACK

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("names", [("x-forwarded-for",), ("forwarded",), ("via",), ("x-real-ip",),
                                       ("forwarded", "x-forwarded-host")])
    def test_proxy_headers(self, world, op_req, names):
        _put(world)
        r = _run(world, op_req(proof=_proof(proxies=names)))
        assert r.reason_code == REASON_PROXY_HEADERS_PRESENT

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("cwd", ["/mount/src", "/mount/src/my-app", "/mount/src/x/y"])
    def test_hosted_cwd(self, world, op_req, cwd):
        _put(world)
        assert _run(world, op_req(), cwd=cwd).reason_code == REASON_HOSTED_RUNTIME

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("key", ["STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"])
    def test_hosted_env(self, world, op_req, key):
        _put(world)
        r = _run(world, op_req(), environ={ENV: str(world["data"]), key: "1"})
        assert r.reason_code == REASON_HOSTED_RUNTIME

    @pytest.mark.parametrize("key", ["STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"])
    def test_hosted_env_empty_value_is_not_a_marker(self, world, key):
        r = _run(world, _list(), environ={ENV: str(world["data"]), key: ""})
        assert r.ok is True

    def test_hosted_cwd_prefix_only_at_start(self, world):
        assert _run(world, _list(), cwd="/home/mount/src").ok is True

    def test_proof_fields_revalidated_not_trusting_truthiness(self, world):
        p = _proof()
        object.__setattr__(p, "headers_present", 1)           # truthy 但不是 True
        assert _run(world, _list(p)).reason_code == REASON_NO_REQUEST_CONTEXT

    @pytest.mark.parametrize("field,value,code", [
        ("bind_address", ["127.0.0.1"], REASON_BIND_NOT_LOOPBACK),
        ("request_host", ["localhost"], REASON_HOST_NOT_LOOPBACK),
        ("request_host", 7, REASON_HOST_NOT_LOOPBACK),
    ])
    def test_unhashable_or_wrong_type_proof_values_fail_closed(self, world, field, value, code):
        p = _proof()
        object.__setattr__(p, field, value)
        assert _run(world, _list(p)).reason_code == code

    def test_proxy_names_revalidated_even_if_tuple_swapped(self, world):
        p = _proof()
        object.__setattr__(p, "proxy_header_names", ["via"])    # 非空 list
        assert _run(world, _list(p)).reason_code == REASON_PROXY_HEADERS_PRESENT


class TestEnableAndOrder:
    @pytest.mark.parametrize("env", [{}, {ENV: ""}, {"OTHER": "x"}])
    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_not_enabled(self, world, env, op_req):
        r = _run(world, op_req(), environ=env)
        assert (r.ok, r.reason_code, r.filenames, r.vm) == (False, REASON_NOT_ENABLED, (), None)

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_not_enabled_touches_no_filesystem(self, world, monkeypatch, op_req):
        def boom(*a, **k):
            raise AssertionError("filesystem access while not enabled")
        with monkeypatch.context() as m:
            for name in ("getcwd", "stat", "lstat", "scandir", "listdir", "open", "fstat", "readlink",
                         "access", "read"):
                m.setattr(os, name, boom)
            for name in ("resolve", "is_dir", "exists", "stat", "iterdir", "is_file"):
                m.setattr(Path, name, boom)
            r = svc.run_local_lookup(op_req(), environ={}, now=NOW)
        assert r.reason_code == REASON_NOT_ENABLED

    def test_not_enabled_beats_every_other_failure(self, world):
        bad = _proof(bind="0.0.0.0", present=True, host="example.com", proxies=("via",))
        r = _run(world, _list(bad), environ={}, cwd="/mount/src")
        assert r.reason_code == REASON_NOT_ENABLED

    # 條件依序：每一個 breaker 單獨成立 → 對應碼；兩個以上同時成立 → 取較前者
    BREAKERS = [
        (REASON_BIND_NOT_LOOPBACK, dict(bind="0.0.0.0")),
        (REASON_NO_REQUEST_CONTEXT, dict(present=False)),
        (REASON_HOST_NOT_LOOPBACK, dict(host="example.com")),
        (REASON_PROXY_HEADERS_PRESENT, dict(proxies=("via",))),
    ]

    def test_fixed_order_of_proof_conditions(self, world):
        for i, (code_i, kw_i) in enumerate(self.BREAKERS):
            for code_j, kw_j in self.BREAKERS[i + 1:]:
                kw = dict(kw_i)
                kw.update(kw_j)
                if kw.get("present") is False:
                    kw.pop("host", None)
                    kw.pop("proxies", None)
                r = _run(world, _list(_proof(**kw)))
                assert r.reason_code == code_i, (code_i, code_j)

    def test_hosted_comes_after_proof_conditions(self, world):
        r = _run(world, _list(_proof(host="example.com")), cwd="/mount/src")
        assert r.reason_code == REASON_HOST_NOT_LOOPBACK
        r = _run(world, _list(_proof(proxies=("via",))), environ={ENV: str(world["data"]),
                                                                  "STREAMLIT_SHARING_MODE": "1"})
        assert r.reason_code == REASON_PROXY_HEADERS_PRESENT

    def test_proof_checked_before_bad_symbol_and_before_dir(self, world):
        r = _run(world, _query(symbol="not a symbol", proof=_proof(bind="0.0.0.0")))
        assert r.reason_code == REASON_BIND_NOT_LOOPBACK
        r = _run(world, _list(_proof(bind="0.0.0.0")), environ={ENV: "relative/dir"})
        assert r.reason_code == REASON_BIND_NOT_LOOPBACK

    def test_symbol_checked_before_directory(self, world):
        r = _run(world, _query(symbol="12"), environ={ENV: str(world["tmp"] / "does_not_exist")})
        assert r.reason_code == REASON_BAD_REQUEST

    def test_directory_checked_before_filename(self, world):
        r = _run(world, _query(filename="../x.csv"), environ={ENV: str(world["tmp"] / "nope")})
        assert r.reason_code == REASON_DIR_INVALID

    def test_unknown_op_is_bad_request(self, world):
        req = _list()
        object.__setattr__(req, "op", "bogus")
        r = _run(world, req)
        assert (r.op, r.ok, r.reason_code) == (OP_LIST, False, REASON_BAD_REQUEST)

    def test_type_violations_raise_fixed_messages(self, world):
        with pytest.raises(TypeError):
            svc.run_local_lookup("not a request", environ={})        # type: ignore[arg-type]
        with pytest.raises(TypeError):
            svc.run_local_lookup(None, environ={})                    # type: ignore[arg-type]
        with pytest.raises(TypeError):
            svc.run_local_lookup(_proof(), environ={})                # type: ignore[arg-type]

    def test_every_failure_code_is_in_fixed_set(self, world):
        for kw in (dict(bind=None), dict(present=False), dict(host=None), dict(proxies=("via",))):
            assert _run(world, _list(_proof(**kw))).reason_code in REASON_CODE_SET


# ═══ 2. 受控目錄 ═══════════════════════════════════════════════════════
class TestControlledDirectory:
    @pytest.mark.parametrize("op_req", [_list, lambda: _query()])
    def test_relative_path(self, world, monkeypatch, op_req):
        monkeypatch.chdir(world["tmp"])                              # 「data」相對於真 cwd 其實存在
        r = _run(world, op_req(), environ={ENV: "data"})
        assert r.reason_code == REASON_DIR_INVALID

    @pytest.mark.parametrize("op_req", [_list, lambda: _query()])
    def test_nonexistent(self, world, op_req):
        r = _run(world, op_req(), environ={ENV: str(world["tmp"] / "nope")})
        assert r.reason_code == REASON_DIR_INVALID

    @pytest.mark.parametrize("op_req", [_list, lambda: _query()])
    def test_path_is_a_file_not_dir(self, world, op_req):
        f = world["tmp"] / "afile"
        f.write_bytes(b"x")
        assert _run(world, op_req(), environ={ENV: str(f)}).reason_code == REASON_DIR_INVALID

    @pytest.mark.parametrize("value", ["/tmp/x\x00y", 123, b"/tmp", ["/tmp"]])
    def test_bad_env_values(self, world, value):
        assert _run(world, _list(), environ={ENV: value}).reason_code == REASON_DIR_INVALID

    def test_whitespace_only_is_invalid_not_disabled(self, world):
        assert _run(world, _list(), environ={ENV: " "}).reason_code == REASON_DIR_INVALID

    @pytest.mark.parametrize("op_req", [_list, lambda: _query()])
    @pytest.mark.parametrize("proc", [True, False])
    @pytest.mark.parametrize("rel", ["", "data_cache", "data_cache/forward_test", "sub"])
    def test_inside_repo_root(self, world, monkeypatch, op_req, rel, proc):
        if not proc:                                                  # 非 Linux 的情形：只剩路徑版檢查也必須擋住
            monkeypatch.setattr(svc, "_fd_realpath", lambda fd: None)
        d = world["repo"] / rel if rel else world["repo"]
        d.mkdir(parents=True, exist_ok=True)
        assert _run(world, op_req(), environ={ENV: str(d)}).reason_code == REASON_DIR_INSIDE_REPO

    def test_ancestor_of_repo_is_rejected(self, world):
        assert _run(world, _list(), environ={ENV: str(world["tmp"])}).reason_code == REASON_DIR_INSIDE_REPO

    @pytest.mark.parametrize("op_req", [_list, lambda: _query()])
    def test_inside_cwd_or_equal_or_ancestor(self, world, op_req):
        inner = world["cwd"] / "inner"
        inner.mkdir()
        for d in (inner, world["cwd"], world["tmp"]):
            assert _run(world, op_req(), environ={ENV: str(d)}).reason_code == REASON_DIR_INSIDE_REPO

    def test_symlink_dir_into_repo_rejected(self, world):
        link = world["tmp"] / "linkdir"
        link.symlink_to(world["repo"], target_is_directory=True)
        assert _run(world, _list(), environ={ENV: str(link)}).reason_code == REASON_DIR_INSIDE_REPO

    def test_symlink_dir_into_cwd_rejected(self, world):
        link = world["tmp"] / "linkdir2"
        link.symlink_to(world["cwd"], target_is_directory=True)
        assert _run(world, _list(), environ={ENV: str(link)}).reason_code == REASON_DIR_INSIDE_REPO

    def test_symlink_dir_to_legit_dir_is_resolved_and_accepted(self, world):
        _put(world)
        link = world["tmp"] / "okdir"
        link.symlink_to(world["data"], target_is_directory=True)
        r = _run(world, _list(), environ={ENV: str(link)})
        assert (r.ok, r.filenames) == (True, ("a.csv",))

    def test_default_repo_root_is_derived_from_module_location(self, world):
        real_repo = Path(svc.__file__).resolve().parents[2]
        assert (real_repo / "tests").is_dir()
        r = svc.run_local_lookup(_list(), environ={ENV: str(real_repo / "tests")}, now=NOW, cwd=world["cwd"])
        assert r.reason_code == REASON_DIR_INSIDE_REPO
        r = svc.run_local_lookup(_list(), environ={ENV: str(real_repo / "tests")}, now=NOW, cwd=world["cwd"],
                                 repo_root=None)
        assert r.reason_code == REASON_DIR_INSIDE_REPO

    def test_defaults_work_for_unrelated_tmp_dir(self, world):
        _put(world)
        r = svc.run_local_lookup(_query(), environ={ENV: str(world["data"])}, now=NOW)
        assert r.ok is True

    def test_default_cwd_is_os_getcwd(self, world, monkeypatch):
        _put(world)
        monkeypatch.chdir(world["data"])                       # 真 cwd＝受控目錄 → 必須被當成 cwd 內
        r = svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now=NOW,
                                 repo_root=world["repo"])
        assert r.reason_code == REASON_DIR_INSIDE_REPO

    def test_getcwd_failure_fails_closed(self, world, monkeypatch):
        def boom():
            raise FileNotFoundError
        monkeypatch.setattr(svc.os, "getcwd", boom)
        r = svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now=NOW, repo_root=world["repo"])
        assert r.reason_code == REASON_DIR_INVALID

    def test_unresolvable_repo_root_fails_closed(self, world):
        r = _run(world, _list(), repo_root="a\x00b")
        assert r.reason_code == REASON_DIR_INVALID


# ═══ 3. list ═══════════════════════════════════════════════════════════
class TestList:
    def test_empty_dir(self, world):
        r = _run(world, _list())
        assert (r.ok, r.filenames, r.vm) == (True, (), None)

    def test_sorted_and_only_csv(self, world):
        for n in ("b.csv", "a.csv", "c.csv", "notes.txt", "x.csv.bak", "z.CSV", ".hidden.csv", ".csv"):
            (world["data"] / n).write_bytes(b"x")
        r = _run(world, _list())
        assert r.filenames == ("a.csv", "b.csv", "c.csv")

    def test_result_is_sorted_regardless_of_scandir_order(self, world, monkeypatch):
        for n in ("b.csv", "a.csv", "c.csv"):
            (world["data"] / n).write_bytes(b"x")
        real_scandir = os.scandir

        class _Ctx:
            def __enter__(self):
                self._it = real_scandir(world["data"])
                return iter(sorted(self._it.__enter__(), key=lambda e: e.name, reverse=True))

            def __exit__(self, *a):
                return self._it.__exit__(*a)

        monkeypatch.setattr(svc.os, "scandir", lambda p: _Ctx())
        assert _run(world, _list()).filenames == ("a.csv", "b.csv", "c.csv")

    def test_not_recursive(self, world):
        sub = world["data"] / "sub"
        sub.mkdir()
        (sub / "deep.csv").write_bytes(b"x")
        (world["data"] / "top.csv").write_bytes(b"x")
        assert _run(world, _list()).filenames == ("top.csv",)

    def test_strange_names_are_filtered_not_fatal(self, world):
        d = world["data"]
        (d / "ok.csv").write_bytes(b"x")
        (d / "a\\b.csv").write_bytes(b"x")               # POSIX 合法、L0 回應會拒 → L3 必須先過濾
        (d / "new\nline.csv").write_bytes(b"x")
        (d / "ctl\x01.csv").write_bytes(b"x")
        with open(os.path.join(os.fsencode(d), b"\xff\xfe.csv"), "wb") as fh:
            fh.write(b"x")
        (d / "dir.csv").mkdir()
        os.mkfifo(d / "fifo.csv")
        (world["outside"] / "t.csv").write_bytes(b"x")
        (d / "link_out.csv").symlink_to(world["outside"] / "t.csv")
        (world["repo"] / "r.csv").write_bytes(b"x")
        (d / "link_repo.csv").symlink_to(world["repo"] / "r.csv")
        (d / "link_in.csv").symlink_to(d / "ok.csv")
        (d / "dangling.csv").symlink_to(d / "missing")
        r = _run(world, _list())
        assert (r.ok, r.filenames) == (True, ("ok.csv",))

    def test_listing_does_not_read_file_contents(self, world, monkeypatch):
        _put(world)
        calls = []
        real_read = os.read
        monkeypatch.setattr(svc.os, "read", lambda *a, **k: calls.append(a) or real_read(*a, **k))
        real_open = os.open

        def only_dirs(path, flags, *a, **k):
            if not flags & getattr(os, "O_DIRECTORY", 0):
                pytest.fail("non-directory open while listing")
            return real_open(path, flags, *a, **k)

        monkeypatch.setattr(svc.os, "open", only_dirs)
        assert _run(world, _list()).ok is True
        assert calls == []

    def test_list_limit_exact_ok_and_over_fails_loud_no_truncation(self, world):
        for i in range(svc.MAX_LIST_FILENAMES):
            (world["data"] / f"f{i:04d}.csv").write_bytes(b"x")
        r = _run(world, _list())
        assert r.ok is True and len(r.filenames) == svc.MAX_LIST_FILENAMES
        (world["data"] / "one_more.csv").write_bytes(b"x")
        r = _run(world, _list())
        assert (r.ok, r.reason_code, r.filenames) == (False, REASON_DIR_INVALID, ())

    def test_list_limit_constant_is_500(self):
        assert svc.MAX_LIST_FILENAMES == 500

    def test_scan_limit_counts_non_csv_entries(self, world, monkeypatch):
        monkeypatch.setattr(svc, "MAX_SCAN_ENTRIES", 5)
        for i in range(5):
            (world["data"] / f"n{i}.txt").write_bytes(b"x")
        assert _run(world, _list()).ok is True
        (world["data"] / "n5.txt").write_bytes(b"x")
        assert _run(world, _list()).reason_code == REASON_DIR_INVALID

    def test_scandir_oserror_is_dir_invalid(self, world, monkeypatch):
        def boom(*a, **k):
            raise PermissionError(errno.EACCES, "SECRETPATH")
        monkeypatch.setattr(svc.os, "scandir", boom)
        r = _run(world, _list())
        assert r.reason_code == REASON_DIR_INVALID
        assert "SECRETPATH" not in _all_text(r)

    def test_entry_is_file_oserror_skips_entry_only(self, world, monkeypatch):
        _put(world, "good.csv")
        _put(world, "bad.csv")
        real_scandir = os.scandir

        class _Entry:
            def __init__(self, e):
                self._e, self.name = e, e.name

            def is_file(self, follow_symlinks=True):
                if self.name == "bad.csv":
                    raise OSError(errno.EIO, "x")
                return self._e.is_file(follow_symlinks=follow_symlinks)

            def stat(self, follow_symlinks=True):
                return self._e.stat(follow_symlinks=follow_symlinks)

        class _Ctx:
            def __enter__(self):
                self._it = real_scandir(world["data"])
                return (_Entry(e) for e in self._it.__enter__())

            def __exit__(self, *a):
                return self._it.__exit__(*a)

        monkeypatch.setattr(svc.os, "scandir", lambda p: _Ctx())
        assert _run(world, _list()).filenames == ("good.csv",)


# ═══ 4. query：檔名與檔案 ═══════════════════════════════════════════════
class TestQueryFilename:
    @pytest.mark.parametrize("name", [
        "/abs/a.csv", "../a.csv", "..", ".", "sub/a.csv", "a\\b.csv", "a\x00.csv", ".hidden.csv", ".csv",
        "a.txt", "a.CSV", "a.Csv", "a.csv.bak", "a", "C:a.csv", "new\nline.csv", "a.csv ", "a\x01.csv",
        "\udcff.csv",
    ])
    def test_invalid_filenames(self, world, name):
        _put(world)
        r = _run(world, _query(filename=name))
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_FILE_INVALID, None)

    def test_directory_masquerading_as_csv(self, world):
        (world["data"] / "d.csv").mkdir()
        assert _run(world, _query("d.csv")).reason_code == REASON_FILE_NOT_REGULAR

    def test_fifo_is_not_regular_and_does_not_hang(self, world):
        fifo = world["data"] / "p.csv"
        os.mkfifo(fifo)
        r = _within(5, _run, world, _query("p.csv"), unblock=_unblock_fifo(fifo))
        assert r.reason_code == REASON_FILE_NOT_REGULAR

    def test_missing_file_is_unreadable(self, world):
        assert _run(world, _query("nope.csv")).reason_code == REASON_FILE_UNREADABLE

    def test_symlink_to_repo_file_rejected(self, world):
        (world["repo"] / "secret.csv").write_bytes(_csv())
        (world["data"] / "l.csv").symlink_to(world["repo"] / "secret.csv")
        r = _run(world, _query("l.csv"))
        assert (r.ok, r.reason_code) == (False, REASON_DIR_INSIDE_REPO)

    def test_symlink_to_outside_controlled_dir_rejected(self, world):
        (world["outside"] / "o.csv").write_bytes(_csv())
        (world["data"] / "l.csv").symlink_to(world["outside"] / "o.csv")
        r = _run(world, _query("l.csv"))
        assert (r.ok, r.reason_code) == (False, REASON_FILE_INVALID)

    def test_symlink_inside_controlled_dir_also_rejected(self, world):
        _put(world, "real.csv")
        (world["data"] / "l.csv").symlink_to(world["data"] / "real.csv")
        assert _run(world, _query("l.csv")).reason_code == REASON_FILE_INVALID

    def test_dangling_symlink_rejected(self, world):
        (world["data"] / "l.csv").symlink_to(world["outside"] / "gone.csv")
        assert _run(world, _query("l.csv")).reason_code == REASON_FILE_INVALID

    def test_swap_to_symlink_after_checks_is_blocked_by_o_nofollow(self, world, monkeypatch):
        _put(world, "f.csv")
        secret = world["outside"] / "target.csv"
        secret.write_bytes(_csv())                                  # 若被跟隨會讀成功
        real_open = os.open
        swapped = []

        def swapping_open(path, flags, *a, **k):
            if str(path).endswith("f.csv") and not swapped:
                swapped.append(1)
                target = world["data"] / "f.csv"
                os.remove(target)
                os.symlink(secret, target)
            return real_open(path, flags, *a, **k)

        monkeypatch.setattr(svc.os, "open", swapping_open)
        r = _run(world, _query("f.csv"))
        assert swapped and r.ok is False and r.reason_code == REASON_FILE_UNREADABLE

    def test_oflags_include_nofollow_cloexec_nonblock_where_available(self):
        assert svc._OPEN_FLAGS & os.O_RDONLY == os.O_RDONLY
        for name in ("O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK"):
            if hasattr(os, name):
                assert svc._OPEN_FLAGS & getattr(os, name), name

    def test_no_exists_then_open_pattern(self):
        src = SVC_PATH.read_text(encoding="utf-8")
        for bad in (".exists(", ".is_file(", "os.path.exists", "os.path.isfile"):
            if bad == ".is_file(":
                assert "entry.is_file(follow_symlinks=False)" in src
                assert src.count(".is_file(") == 1                    # 只有 scandir 項目用，不用於 query 路徑
            else:
                assert bad not in src, bad

    def test_fd_is_closed_on_every_path(self, world, monkeypatch):
        opened, closed = [], []
        real_open, real_close = os.open, os.close

        def o(*a, **k):
            fd = real_open(*a, **k)
            opened.append(fd)
            return fd

        def c(fd):
            closed.append(fd)
            return real_close(fd)

        monkeypatch.setattr(svc.os, "open", o)
        monkeypatch.setattr(svc.os, "close", c)
        (world["data"] / "d.csv").mkdir()
        big = world["data"] / "big.csv"
        big.write_bytes(b"x" * (MAX_FILE_BYTES + 1))
        _put(world, "ok.csv")
        for n in ("d.csv", "big.csv", "ok.csv"):
            _run(world, _query(n))
        assert opened and sorted(opened) == sorted(closed)

    def test_fstat_oserror_is_unreadable_and_closes(self, world, monkeypatch):
        _put(world)
        hook = _TargetFstat(monkeypatch, "file", _raise_eio)           # 只對「檔案 fd」注入（目錄 fd 與 pytest 的 fstat 不受影響）
        r = _run(world, _query())
        assert hook.hits and len(hook.hits) == 1
        assert r.reason_code == REASON_FILE_UNREADABLE and len(hook.opened) == 2 and sorted(hook.opened) == sorted(hook.closed)
        assert "SECRET" not in _all_text(r)

    def test_fstat_injection_does_not_outlive_the_target_fd(self, world, monkeypatch):
        """目標 fd 一關閉就不再注入：fd 號碼被重用（例如 pytest 或之後的 pipe）時，`os.fstat` 必須是真的。"""
        _put(world)
        hook = _TargetFstat(monkeypatch, "file", _raise_eio)
        _run(world, _query())
        assert hook.hits
        r, w = os.pipe()
        try:
            assert os.fstat(r).st_nlink >= 1 and os.fstat(w).st_nlink >= 1   # 若殘留注入且號碼重用，這裡會拋 OSError
        finally:
            os.close(r)
            os.close(w)

    def test_read_oserror_is_unreadable(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc.os, "read", lambda *a, **k: (_ for _ in ()).throw(OSError(errno.EIO, "SECRET")))
        r = _run(world, _query())
        assert r.reason_code == REASON_FILE_UNREADABLE


class TestFileSize:
    @staticmethod
    def _sized(n: int) -> bytes:
        """一份**有效**且長度恰為 n bytes 的 CSV（以忽略欄補長）。"""
        base = _csv(extra_header=",pad", extra_cell=",")
        pad = n - len(base)
        assert pad >= 0
        lines = base.decode("utf-8").split("\n")
        rows = [i for i, ln in enumerate(lines) if ln.endswith(",") and not ln.startswith("stock_id")]
        share, extra = divmod(pad, len(rows))                       # csv 單格有 128KiB 上限 → 平均分散到各列
        for k, i in enumerate(rows):
            lines[i] = lines[i] + "p" * (share + (1 if k < extra else 0))
        out = "\n".join(lines).encode("utf-8")
        assert len(out) == n
        return out

    def test_exactly_max_bytes_is_accepted(self, world):
        _put(world, data=self._sized(MAX_FILE_BYTES))
        r = _run(world, _query())
        assert (r.ok, r.reason_code) == (True, None)

    def test_one_byte_over_is_too_large(self, world):
        _put(world, data=self._sized(MAX_FILE_BYTES) + b"\n")
        r = _run(world, _query())
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_FILE_TOO_LARGE, None)

    def test_huge_file_is_rejected_without_reading_everything(self, world, monkeypatch):
        _put(world, data=b"x" * (MAX_FILE_BYTES * 2))
        reads = []
        real_read = os.read
        monkeypatch.setattr(svc.os, "read", lambda *a, **k: reads.append(1) or real_read(*a, **k))
        assert _run(world, _query()).reason_code == REASON_FILE_TOO_LARGE
        assert reads == []                                         # fstat 先擋，連 read 都沒呼叫

    def test_read_cap_when_fstat_lies_about_size(self, world, monkeypatch):
        _put(world, data=b"x" * (MAX_FILE_BYTES + 10))

        class _St:
            st_mode = stat.S_IFREG | 0o644
            st_size = 1
            st_nlink = 1

        hook = _TargetFstat(monkeypatch, "file", lambda fd, st: _St())  # 只對檔案 fd 謊報大小
        total = []
        real_read = os.read
        monkeypatch.setattr(svc.os, "read", lambda fd, n: (lambda b: (total.append(len(b)), b)[1])(real_read(fd, n)))
        r = _run(world, _query())
        assert len(hook.hits) == 1
        assert r.reason_code == REASON_FILE_TOO_LARGE
        assert sum(total) == MAX_FILE_BYTES + 1                    # 最多讀 MAX+1

    def test_constant_is_from_l1(self):
        assert svc.MAX_FILE_BYTES == MAX_FILE_BYTES == 2 * 1024 * 1024


# ═══ 5. 組裝 ═══════════════════════════════════════════════════════════
class TestAssemble:
    def test_ok_vm_mapping_against_independent_arithmetic(self, world):
        _put(world)
        r = _run(world, _query())
        assert (r.op, r.ok, r.reason_code, r.filenames) == (OP_QUERY, True, None, ())
        vm = r.vm
        assert vm.state is QuoteViewState.OK and vm.has_data is True
        assert vm.symbol == "0050"
        assert vm.close_text == "130.00"
        assert vm.as_of_text == "資料日 2026-06-30"
        assert [(c.key, c.value_text) for c in vm.ohlcv] == [
            ("open", "129.00"), ("high", "131.00"), ("low", "128.00"), ("close", "130.00"), ("volume", "1,029")]
        ind = {c.key: c for c in vm.indicators}
        assert ind["ma20"].value_text == "120.50"                  # mean(111..130)
        assert ind["bias20"].value_text == "+7.88%"                # (130-120.5)/120.5
        assert ind["vol_ratio5"].value_text == "1.00 倍"           # 1029 / mean(1024..1028)
        assert ind["support"].value_text == "109.00" and ind["support"].label == "支撐（近20日）"
        assert ind["resistance"].value_text == "131.00" and ind["resistance"].label == "壓力（近20日）"
        assert ind["ma240"].is_missing and ind["ma240"].value_text == TEXT_MISSING   # 30 根 → 缺值，不是 0
        assert not any(c.is_missing for c in vm.ohlcv)

    def test_source_is_declared_by_user_and_fetched_at_unknown(self, world):
        _put(world)
        vm = _run(world, _query()).vm
        assert vm.source_text.endswith("｜使用者自述，未經系統驗證")
        assert "本機匯入" in vm.source_text
        assert vm.fetched_at_text == "抓取時間未知"

    def test_no_import_time_or_mtime_anywhere(self, world):
        _put(world)
        p = world["data"] / "a.csv"
        os.utime(p, (1_000_000_000, 1_000_000_000))                # mtime＝2001-09-09
        text = _all_text(_run(world, _query()))
        for frag in ("2001", "1000000000", "匯入時間", "mtime"):
            assert frag not in text
        stamp = (NOW).isoformat()[:10]
        assert "抓取時間 " not in text and f"抓取時間 {stamp}" not in text

    def test_leading_zero_symbol_preserved(self, world):
        _put(world, data=_csv("0050"))
        assert _run(world, _query(symbol="0050")).vm.symbol == "0050"
        assert _run(world, _query(symbol="0050")).vm.symbol != "50"

    def test_alphanumeric_symbol_and_lowercase_input(self, world):
        _put(world, data=_csv("00631L"))
        assert _run(world, _query(symbol="00631l")).vm.symbol == "00631L"

    def test_zero_volume_is_real_zero_not_missing(self, world):
        _put(world, data=_csv(volume_last=0))
        vol = _run(world, _query()).vm.ohlcv[4]
        assert (vol.value_text, vol.is_missing) == ("0", False)

    @pytest.mark.parametrize("symbol", ["12", "abc", "0050.TW", "0 050", "ＡＢＣＤ", "A050", "1234567"])
    def test_bad_symbol_is_bad_request_without_filesystem(self, world, symbol):
        _put(world)
        r = _run(world, _query(symbol=symbol), environ={ENV: str(world["tmp"] / "nope")})
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_BAD_REQUEST, None)

    def test_bad_symbol_with_existing_file_is_still_bad_request(self, world):
        _put(world)
        assert _run(world, _query(symbol="12")).reason_code == REASON_BAD_REQUEST

    @pytest.mark.parametrize("label,data", [
        ("bad_value", _csv().replace(b",101,", b",abc,", 1)),
        ("missing_value", _csv().replace(b",101,", b",,", 1)),
        ("missing_column", b"stock_id,date,open,close\n0050,2026-06-30,1,1\n"),
        ("stock_id_mismatch", _csv("2330")),
        ("big5", "stock_id,date,open,high,low,close,volume\n中文,2026-06-30,1,1,1,1,1\n".encode("big5")),
        ("header_only_no_data", b"stock_id,date,open,high,low,close,volume\n"),
        ("empty_file", b""),
        ("nul_byte", b"stock_id,date\x00"),
        ("future_date", _csv(end=date(2026, 7, 2))),
        ("duplicate_dates", _csv().replace(b"2026-06-29", b"2026-06-30", 1)),
        ("price_zero", _csv().replace(b",129,", b",0,", 1)),
        ("ohlc_violation", _csv().replace(b",131,", b",120,", 1)),
    ])
    def test_parse_failures_give_missing_vm_and_parse_failed(self, world, label, data):
        _put(world, data=data)
        r = _run(world, _query())
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED), label
        vm = r.vm
        assert vm is not None and vm.state is QuoteViewState.MISSING
        assert vm.has_data is False and vm.close_text is None and vm.ohlcv == () and vm.indicators == ()
        text = _all_text(r)
        assert "查無" not in text and "0.00" not in text
        assert vm.notice_text == "資料未備（非 0）"

    def test_out_of_display_range_close_is_not_presented_as_ok(self, world):
        rows = _csv().decode("utf-8").split("\n")
        rows[-2] = f"0050,{END.isoformat()},2000000,2000001,1999999,2000000,5"
        _put(world, data="\n".join(rows).encode("utf-8"))
        r = _run(world, _query())
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED)
        assert r.vm.state is QuoteViewState.MISSING and r.vm.has_data is False

    @pytest.mark.parametrize("exc", [ValueError("SECRETX"), ArithmeticError("SECRETX"), OverflowError("SECRETX")])
    def test_assembly_errors_become_parse_failed_without_leak(self, world, monkeypatch, exc):
        _put(world)

        def boom(rows):
            raise exc

        monkeypatch.setattr(svc, "rows_to_bars_frame", boom)
        r = _run(world, _query())
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED)
        assert r.vm.state is QuoteViewState.MISSING
        assert "SECRETX" not in _all_text(r)

    def test_invalid_symbol_reported_by_main_parse_is_bad_request(self, world, monkeypatch):
        """縱深防禦：探測通過後，主解析若仍回 INVALID_SYMBOL → bad_request（不是 parse_failed）。"""
        _put(world)
        real = svc.parse_local_ohlcv_csv
        monkeypatch.setattr(svc, "parse_local_ohlcv_csv",
                            lambda b, s, *, today: real(b, s if b == b"" else "x", today=today))
        r = _run(world, _query())
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_BAD_REQUEST, None)

    def test_facts_input_error_becomes_parse_failed(self, world, monkeypatch):
        from src.compute.strategy.stock_research_facts import StockResearchFactsInputError
        _put(world)

        def boom(bars, **kw):
            raise StockResearchFactsInputError("SECRETX")

        monkeypatch.setattr(svc, "build_stock_research_facts", boom)
        r = _run(world, _query())
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED)

    def test_programming_errors_other_than_value_arithmetic_are_not_swallowed(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "rows_to_bars_frame", lambda rows: (_ for _ in ()).throw(KeyError("x")))
        with pytest.raises(KeyError):
            _run(world, _query())

    def test_basis_verified_is_passed_as_keyword_false(self, world, monkeypatch):
        _put(world)
        calls = []
        real = svc.build_stock_research_facts

        def spy(*args, **kw):
            calls.append((args, kw))
            return real(*args, **kw)

        monkeypatch.setattr(svc, "build_stock_research_facts", spy)
        assert _run(world, _query()).ok is True
        assert len(calls) == 1
        args, kw = calls[0]
        assert len(args) == 1 and "basis_verified" in kw and kw["basis_verified"] is False
        assert kw["as_of"] == END

    def test_facts_limitations_reflect_unverified_basis(self, world, monkeypatch):
        """端到端：真 facts 回 `price_basis_verified=False`（若漏傳會是 True）。"""
        _put(world)
        seen = []
        real = svc.build_stock_research_facts

        def spy(*a, **kw):
            f = real(*a, **kw)
            seen.append(f)
            return f

        monkeypatch.setattr(svc, "build_stock_research_facts", spy)
        _run(world, _query())
        assert seen[0].price_basis_verified is False and seen[0].price_basis == "unadjusted_declared"

    def test_builder_calls_use_declared_source_and_no_fetched_at(self, world, monkeypatch):
        _put(world)
        seen = {}
        rq, rr = svc.build_quote_view, svc.build_local_lookup_result

        def q(*a, **kw):
            seen["quote"] = kw
            return rq(*a, **kw)

        def r_(*a, **kw):
            seen["result"] = kw
            return rr(*a, **kw)

        monkeypatch.setattr(svc, "build_quote_view", q)
        monkeypatch.setattr(svc, "build_local_lookup_result", r_)
        _run(world, _query())
        assert seen["quote"]["fetched_at"] is None and seen["quote"]["loaded"] is True
        assert seen["quote"]["fetch_error"] is None
        assert seen["result"]["source_user_declared"] is True
        assert seen["result"]["as_of"] == "2026-06-30" and isinstance(seen["result"]["as_of"], str)
        assert seen["result"]["volume"] == 1029 and seen["result"]["open_"] == 129

    def test_missing_vm_also_declares_user_source(self, world, monkeypatch):
        _put(world, data=_csv().replace(b",101,", b",abc,", 1))
        seen = []
        rr = svc.build_local_lookup_result
        monkeypatch.setattr(svc, "build_local_lookup_result", lambda *a, **kw: (seen.append(kw), rr(*a, **kw))[1])
        _run(world, _query())
        assert seen and seen[0]["source_user_declared"] is True

    def test_parse_receives_taipei_today(self, world, monkeypatch):
        _put(world)
        seen = []
        real = svc.parse_local_ohlcv_csv
        monkeypatch.setattr(svc, "parse_local_ohlcv_csv", lambda b, s, *, today: (seen.append(today), real(b, s, today=today))[1])
        _run(world, _query())
        assert seen[-1] == TODAY_TPE


class TestStaleAndTaipeiDay:
    @staticmethod
    def _chip(world, now, end):
        _put(world, data=_csv(end=end))
        r = _run(world, _query(), now=now)
        assert r.ok is True
        return r.vm.chip_text, r.vm.state

    def test_weekday_boundary_uses_shared_constant(self, world):
        today = TODAY_TPE
        exp = expected_latest_trading_day(today=today)
        assert exp == today
        assert self._chip(world, NOW, exp - timedelta(days=STALE_DAYS_DAILY)) == ("資料正常", QuoteViewState.OK)
        assert self._chip(world, NOW, exp - timedelta(days=STALE_DAYS_DAILY + 1)) == ("資料過期", QuoteViewState.STALE)

    def test_weekend_uses_expected_trading_day(self, world):
        sat = datetime(2026, 6, 27, 4, 0, tzinfo=timezone.utc)      # 台北 2026-06-27 週六
        assert date(2026, 6, 27).weekday() == 5
        exp = expected_latest_trading_day(today=date(2026, 6, 27))
        assert exp == date(2026, 6, 26)
        assert self._chip(world, sat, exp - timedelta(days=STALE_DAYS_DAILY))[1] is QuoteViewState.OK
        assert self._chip(world, sat, exp - timedelta(days=STALE_DAYS_DAILY + 1))[1] is QuoteViewState.STALE

    def test_stale_still_shows_data(self, world):
        _put(world, data=_csv(end=date(2026, 6, 1)))
        r = _run(world, _query())
        assert r.ok is True and r.vm.has_data is True and r.vm.state is QuoteViewState.STALE

    def test_taipei_midnight_boundary(self, world):
        """UTC 還是 6/30，台北已是 7/1 00:30：末列 7/1 不算「未來日」。"""
        now = datetime(2026, 6, 30, 16, 30, tzinfo=timezone.utc)
        _put(world, data=_csv(end=date(2026, 7, 1)))
        assert _run(world, _query(), now=now).ok is True
        before = datetime(2026, 6, 30, 15, 59, tzinfo=timezone.utc)   # 台北 6/30 23:59
        r = _run(world, _query(), now=before)
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED)

    def test_now_with_non_utc_offset(self, world):
        now = datetime(2026, 7, 1, 0, 30, tzinfo=timezone(timedelta(hours=8)))
        _put(world, data=_csv(end=date(2026, 7, 1)))
        assert _run(world, _query(), now=now).ok is True

    def test_default_now_is_real_clock_not_fixed(self, world):
        end = date.today()
        _put(world, data=_csv(end=end - timedelta(days=1)))
        r = svc.run_local_lookup(_query(), environ={ENV: str(world["data"])}, repo_root=world["repo"],
                                 cwd=world["cwd"])
        assert r.ok is True


# ═══ 6. 洩漏 ═══════════════════════════════════════════════════════════
class TestNoLeak:
    MARK = "ZZSECRETMARKZZ"

    def _scenario_world(self, tmp_path):
        d = tmp_path / f"dir_{self.MARK}"
        d.mkdir()
        (tmp_path / "repo").mkdir()
        (tmp_path / "cwd").mkdir()
        return d

    def _go(self, tmp_path, request, **kw):
        d = self._scenario_world(tmp_path) if not (tmp_path / f"dir_{self.MARK}").exists() \
            else tmp_path / f"dir_{self.MARK}"
        env = kw.pop("environ", {ENV: str(d)})
        return d, svc.run_local_lookup(request, environ=env, now=NOW, repo_root=tmp_path / "repo",
                                       cwd=tmp_path / "cwd", **kw)

    @pytest.mark.parametrize("variant", [
        "bad_cell", "bad_header", "big5", "missing_file", "dir_named_csv", "oversize", "mismatch",
    ])
    def test_failures_expose_no_path_name_or_content(self, tmp_path, caplog, capsys, variant):
        caplog.set_level("DEBUG")
        d = self._scenario_world(tmp_path)
        name = f"file_{self.MARK}.csv"
        body = {
            "bad_cell": _csv().replace(b",101,", f",{self.MARK},".encode(), 1),
            "bad_header": f"{self.MARK},date\n{self.MARK},{self.MARK}\n".encode(),
            "big5": f"stock_id,date\n{self.MARK}中文,x\n".encode("big5"),
            "mismatch": _csv(symbol="2330"),
        }.get(variant)
        if variant == "dir_named_csv":
            (d / name).mkdir()
        elif variant == "oversize":
            (d / name).write_bytes(self.MARK.encode() * (MAX_FILE_BYTES // 5))
        elif body is not None:
            (d / name).write_bytes(body)
        _, r = self._go(tmp_path, _query(filename=name))
        assert r.ok is False and r.reason_code in REASON_CODE_SET
        cap = capsys.readouterr()
        blob = _all_text(r) + caplog.text + cap.out + cap.err
        assert self.MARK not in blob and str(tmp_path) not in blob and "dir_" not in blob

    def test_success_exposes_no_path_or_filename(self, tmp_path, caplog, capsys):
        caplog.set_level("DEBUG")
        d = self._scenario_world(tmp_path)
        name = f"file_{self.MARK}.csv"
        (d / name).write_bytes(_csv())
        _, r = self._go(tmp_path, _query(filename=name))
        assert r.ok is True
        blob = _all_text(r) + caplog.text + capsys.readouterr().out
        assert self.MARK not in blob and str(tmp_path) not in blob

    def test_list_exposes_filenames_only_not_directory(self, tmp_path, caplog, capsys):
        caplog.set_level("DEBUG")
        d = self._scenario_world(tmp_path)
        (d / "ok.csv").write_bytes(b"x")
        _, r = self._go(tmp_path, _list())
        assert r.filenames == ("ok.csv",)
        blob = _all_text(r) + caplog.text + capsys.readouterr().out
        assert self.MARK not in blob and str(tmp_path) not in blob

    @pytest.mark.parametrize("which", ["dir_invalid", "inside_repo", "scandir_error"])
    def test_directory_failures_expose_nothing(self, tmp_path, caplog, capsys, which, monkeypatch):
        caplog.set_level("DEBUG")
        d = self._scenario_world(tmp_path)
        env = {ENV: str(tmp_path / f"missing_{self.MARK}")}
        if which == "inside_repo":
            env = {ENV: str(tmp_path / "repo")}
        elif which == "scandir_error":
            env = {ENV: str(d)}
            monkeypatch.setattr(svc.os, "scandir",
                                lambda p: (_ for _ in ()).throw(PermissionError(13, self.MARK, str(d))))
        _, r = self._go(tmp_path, _list(), environ=env)
        assert r.ok is False
        blob = _all_text(r) + caplog.text + capsys.readouterr().out
        assert self.MARK not in blob and str(tmp_path) not in blob

    def test_reason_codes_always_in_fixed_set(self, world):
        scenarios = [
            lambda: _run(world, _list(), environ={}),
            lambda: _run(world, _query("nope.csv")),
            lambda: _run(world, _query("../x.csv")),
            lambda: _run(world, _query(symbol="12")),
        ]
        for s in scenarios:
            assert s().reason_code in REASON_CODE_SET

    def test_repr_of_request_hides_secret_fields(self, world):
        text = repr(_query(filename="FILENAME_MARK.csv", symbol="0050"))
        assert "FILENAME_MARK" not in text and "0050" not in text


# ═══ 6b. R23.59／P-M2j：平台、檔名、短序列、目錄 fd、硬連結、型別 ═══════════════════
def _boom_fs(m):
    def boom(*a, **k):
        raise AssertionError("filesystem access")
    for name in ("getcwd", "stat", "lstat", "scandir", "listdir", "open", "fstat", "readlink", "access", "read"):
        m.setattr(os, name, boom)
    for name in ("resolve", "is_dir", "exists", "stat", "iterdir", "is_file"):
        m.setattr(Path, name, boom)


class TestPlatformGate:
    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("name", ["nt", "java", "", "Posix", "posix ", "darwin", 5, b"posix", ["posix"]])
    def test_non_posix_os_name_is_not_enabled_without_fs_access(self, world, monkeypatch, op_req, name):
        with monkeypatch.context() as m:
            _boom_fs(m)
            r = svc.run_local_lookup(op_req(), environ={ENV: str(world["data"])}, now=NOW, os_name=name)
        assert (r.ok, r.reason_code, r.filenames, r.vm) == (False, REASON_NOT_ENABLED, (), None)

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("name", ["nt", "java", None, "", 5])
    def test_default_comes_from_os_name_and_unknown_is_not_safe(self, world, monkeypatch, op_req, name):
        with monkeypatch.context() as m:
            _boom_fs(m)
            m.setattr(os, "name", name)
            r = svc.run_local_lookup(op_req(), environ={ENV: str(world["data"])}, now=NOW)
        assert r.reason_code == REASON_NOT_ENABLED

    def test_posix_is_accepted(self, world):
        _put(world)
        assert svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now=NOW, repo_root=world["repo"],
                                    cwd=world["cwd"], os_name="posix").ok is True

    def test_platform_is_checked_before_proof_and_env(self, world):
        r = svc.run_local_lookup(_list(_proof(bind="0.0.0.0")), environ={ENV: str(world["data"])}, now=NOW,
                                 os_name="nt")
        assert r.reason_code == REASON_NOT_ENABLED

    def test_type_checks_come_before_platform(self, world):
        r = svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now="x", os_name="nt")  # type: ignore[arg-type]
        assert r.reason_code == REASON_BAD_REQUEST


class TestWindowsLikeNames:
    RESERVED = (["CON", "PRN", "AUX", "NUL"] + [f"COM{i}" for i in range(1, 10)] + [f"LPT{i}" for i in range(1, 10)])

    def test_reserved_set_is_exact(self):
        assert set(self.RESERVED) == set(svc.WINDOWS_RESERVED_NAMES) and len(svc.WINDOWS_RESERVED_NAMES) == 22

    @pytest.mark.parametrize("base", RESERVED)
    @pytest.mark.parametrize("variant", ["{}", "{}", "{l}", "{t}"])
    def test_reserved_names_rejected_for_query(self, world, base, variant):
        name = variant.format(base, l=base.lower(), t=base.title()) + ".csv"
        _put(world, name)
        assert _run(world, _query(name)).reason_code == REASON_FILE_INVALID

    def test_reserved_names_filtered_from_list_but_lookalikes_kept(self, world):
        for n in ("con.csv", "CON.csv", "Com1.csv", "lpt9.csv", "nul.csv", "aux.csv", "prn .csv", "con.x.csv",
                  "COM10.csv", "console.csv", "com.csv", "lpt0.csv", "a.con.csv", "x .csv", "acon.csv"):
            _put(world, n)
        r = _run(world, _list())
        assert r.filenames == ("COM10.csv", "a.con.csv", "acon.csv", "com.csv", "console.csv", "lpt0.csv", "x .csv")

    @pytest.mark.parametrize("name", ["a:b.csv", "a.csv:stream", "a.csv:$DATA", ":x.csv", "C:x.csv", "x.csv ", "x.csv.",
                                      "x.csv  ", "x .csv:"])
    def test_colon_and_trailing_space_or_dot_rejected(self, world, name):
        if "/" not in name:
            (world["data"] / name).write_bytes(_csv())
        assert _run(world, _query(name)).reason_code == REASON_FILE_INVALID
        assert name not in _run(world, _list()).filenames

    def test_predicate_directly(self):
        assert svc._name_ok("ok.csv") and svc._name_ok("x .csv") and svc._name_ok("COM10.csv")
        for bad in ("a:b.csv", "con.csv", "x.csv ", "x.csv.", "CON.CSV", "Aux.csv", "lpt1.csv", "nul .csv"):
            assert not svc._name_ok(bad), bad


class TestShortSequencesAreMissingNotZero:
    @staticmethod
    def _vm(world, n, **kw):
        _put(world, data=_csv(n=n, **kw))
        r = _run(world, _query())
        assert r.ok is True, (n, r.reason_code)
        return r.vm, {c.key: c for c in r.vm.indicators}

    @pytest.mark.parametrize("n,missing", [
        (5, {"ma20", "ma240", "bias20", "vol_ratio5"}),
        (10, {"ma20", "ma240", "bias20"}),
        (19, {"ma20", "ma240", "bias20"}),
        (20, {"ma240", "bias20"}),
        (21, {"ma240"}),
    ])
    def test_missing_cells_are_text_missing(self, world, n, missing):
        vm, ind = self._vm(world, n)
        for key in ("ma20", "ma240", "bias20", "vol_ratio5"):
            c = ind[key]
            if key in missing:
                assert (c.is_missing, c.value_text) == (True, TEXT_MISSING), (n, key)
            else:
                assert c.is_missing is False and c.value_text != TEXT_MISSING, (n, key)
        for key in missing:                                       # 絕不是 0／close／0 倍的偽值
            t = ind[key].value_text
            assert t not in ("0.00%", "+0.00%", "0.00 倍", "0.00", vm.close_text), (n, key, t)

    def test_values_when_present_are_real_numbers(self, world):
        vm, ind = self._vm(world, 21)
        assert ind["ma20"].value_text == "111.50"                  # mean(close 102..121)
        assert ind["bias20"].value_text.startswith("+") and ind["vol_ratio5"].value_text.endswith("倍")
        _, ind20 = self._vm(world, 20)
        assert ind20["ma20"].value_text == "110.50"                # mean(101..120)

    @pytest.mark.parametrize("n,label", [(5, "（近5根日K）"), (10, "（近10根日K）"), (19, "（近19根日K）"), (20, "（近20日）")])
    def test_support_resistance_label_tells_real_window(self, world, n, label):
        _, ind = self._vm(world, n)
        assert ind["support"].label == "支撐" + label and ind["resistance"].label == "壓力" + label
        assert not ind["support"].is_missing

    def test_f1_overflowing_volume_gives_missing_ratio_not_zero(self, world):
        vm, ind = self._vm(world, 30, volume_all="1.7e308")
        c = ind["vol_ratio5"]
        assert (c.is_missing, c.value_text) == (True, TEXT_MISSING)
        assert "0.0" not in c.value_text

    def test_f1_case_other_cells_still_fine(self, world):
        vm, ind = self._vm(world, 30, volume_all="1.7e308")
        assert ind["ma20"].is_missing is False and ind["bias20"].is_missing is False
        assert vm.ohlcv[3].value_text == "130.00"


def _race_world(world):
    data, evil_root = world["data"], world["repo"] / "sub"
    ctrl = data / "ext" / "x"
    ctrl.mkdir(parents=True)
    (ctrl / "a.csv").write_bytes(_csv())
    (evil_root / "x").mkdir(parents=True)
    (evil_root / "x" / "a.csv").write_bytes(_csv(n=40))          # 與原檔不同（收盤 140.00 vs 130.00）
    (evil_root / "x" / "evil.csv").write_bytes(_csv())

    def swap():
        os.rename(data / "ext", data / "ext_orig")
        os.symlink(evil_root, data / "ext")
    return ctrl, swap


needs_proc = pytest.mark.skipif(not os.path.isdir("/proc/self/fd"), reason="無 /proc/self/fd（非 Linux）")


class TestDirectoryFdRace:
    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("proc", [True, False])
    def test_component_swapped_between_resolve_and_dir_open_fails_closed(self, world, monkeypatch, op_req, proc):
        ctrl, swap = _race_world(world)
        if not proc:
            monkeypatch.setattr(svc, "_fd_realpath", lambda fd: None)
        real_open, done = os.open, []

        def swapping_open(path, flags, *a, **k):
            if flags & getattr(os, "O_DIRECTORY", 0) and not done:
                done.append(1)
                swap()
            return real_open(path, flags, *a, **k)

        monkeypatch.setattr(svc.os, "open", swapping_open)
        r = _run(world, op_req(), environ={ENV: str(ctrl)})
        assert done and (r.ok, r.reason_code) == (False, REASON_DIR_INVALID)
        assert "140.00" not in _all_text(r)

    @needs_proc
    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_swap_before_stat_is_caught_by_proc_realpath(self, world, monkeypatch, op_req):
        ctrl, swap = _race_world(world)
        real_stat, done = svc._stat_dir, []

        def swapping_stat(path):
            if not done:
                done.append(1)
                swap()
            return real_stat(path)

        monkeypatch.setattr(svc, "_stat_dir", swapping_stat)
        r = _run(world, op_req(), environ={ENV: str(ctrl)})
        assert done and (r.ok, r.reason_code) == (False, REASON_DIR_INSIDE_REPO)

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_swap_before_stat_without_proc_fails_closed(self, world, monkeypatch, op_req):
        """無 /proc（取不到 fd 真實路徑）時，resolve→stat 之間的替換 inode 比對看不到 → 一律 fail closed（unknown≠safe）。"""
        ctrl, swap = _race_world(world)
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: None)
        real_stat, done = svc._stat_dir, []

        def swapping_stat(path):
            if not done:
                done.append(1)
                swap()
            return real_stat(path)

        monkeypatch.setattr(svc, "_stat_dir", swapping_stat)
        r = _run(world, op_req(), environ={ENV: str(ctrl)})
        assert done and (r.ok, r.reason_code, r.filenames, r.vm) == (False, REASON_DIR_INVALID, (), None)
        assert "140.00" not in _all_text(r)

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_no_proc_means_dir_invalid_even_for_healthy_dir(self, world, monkeypatch, op_req):
        _put(world)
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: None)
        r = _run(world, op_req())
        assert (r.ok, r.reason_code) == (False, REASON_DIR_INVALID)

    def test_no_proc_closes_the_dir_fd(self, world, monkeypatch):
        _put(world)
        opened, closed = [], []
        real_open, real_close = os.open, os.close
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: None)
        monkeypatch.setattr(svc.os, "open", lambda *a, **k: (opened.append(real_open(*a, **k)), opened[-1])[1])
        monkeypatch.setattr(svc.os, "close", lambda fd: (closed.append(fd), real_close(fd))[1])
        _run(world, _list())
        assert opened and sorted(opened) == sorted(closed)

    @pytest.mark.parametrize("dev_delta,ino_delta", [(1, 0), (0, 1), (1, 1)])
    def test_inode_check_compares_both_dev_and_ino(self, world, monkeypatch, dev_delta, ino_delta):
        _put(world)
        real_stat = svc._stat_dir

        class _Fake:
            def __init__(self, st):
                self.st_dev, self.st_ino, self.st_mode = st.st_dev + dev_delta, st.st_ino + ino_delta, st.st_mode

        monkeypatch.setattr(svc, "_stat_dir", lambda path: _Fake(real_stat(path)))
        assert _run(world, _list()).reason_code == REASON_DIR_INVALID

    @needs_proc
    def test_proc_check_compares_against_both_repo_and_cwd(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: str(world["cwd"] / "elsewhere"))       # cwd 內、repo 外
        assert _run(world, _list()).reason_code == REASON_DIR_INSIDE_REPO
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: str(world["repo"] / "elsewhere"))      # repo 內、cwd 外
        assert _run(world, _list()).reason_code == REASON_DIR_INSIDE_REPO

    @pytest.mark.skipif(os.scandir not in os.supports_fd, reason="平台無 scandir(fd)")
    def test_swap_after_fd_is_bound_does_not_change_what_is_listed(self, world, monkeypatch):
        ctrl, swap = _race_world(world)
        real_scandir, done = os.scandir, []

        def swapping_scandir(arg):
            if not done:
                done.append(1)
                swap()
            return real_scandir(arg)

        monkeypatch.setattr(svc.os, "scandir", swapping_scandir)
        r = _run(world, _list(), environ={ENV: str(ctrl)})
        assert done and r.ok is True and r.filenames == ("a.csv",)    # 不是 evil.csv

    @pytest.mark.skipif(os.open not in os.supports_dir_fd, reason="平台無 dir_fd")
    def test_swap_after_fd_is_bound_does_not_change_what_is_read(self, world, monkeypatch):
        ctrl, swap = _race_world(world)
        real_open, done = os.open, []

        def swapping_open(path, flags, *a, **k):
            if not flags & getattr(os, "O_DIRECTORY", 0) and not done:      # 檔案 open：目錄 fd 已綁定
                done.append(1)
                swap()
            return real_open(path, flags, *a, **k)

        monkeypatch.setattr(svc.os, "open", swapping_open)
        r = _run(world, _query(), environ={ENV: str(ctrl)})
        assert done and r.ok is True
        assert r.vm.close_text == "130.00" and "140.00" not in _all_text(r)

    def test_dir_fd_closed_on_every_failure(self, world, monkeypatch):
        ctrl, swap = _race_world(world)
        opened, closed = [], []
        real_open, real_close, done = os.open, os.close, []

        def o(path, flags, *a, **k):
            if flags & getattr(os, "O_DIRECTORY", 0) and not done:
                done.append(1)
                swap()
            fd = real_open(path, flags, *a, **k)
            opened.append(fd)
            return fd

        monkeypatch.setattr(svc.os, "open", o)
        monkeypatch.setattr(svc.os, "close", lambda fd: (closed.append(fd), real_close(fd))[1])
        assert _run(world, _list(), environ={ENV: str(ctrl)}).reason_code == REASON_DIR_INVALID
        assert opened and sorted(opened) == sorted(closed)

    def test_dir_open_flags(self):
        for name in ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC"):
            if hasattr(os, name):
                assert svc._DIR_FLAGS & getattr(os, name), name

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_fstat_of_dir_oserror_fails_closed(self, world, monkeypatch, op_req):
        _put(world)
        hook = _TargetFstat(monkeypatch, "dir", _raise_eio)            # 只對目錄 fd 注入
        r = _run(world, op_req())
        assert len(hook.hits) == 1
        assert r.reason_code == REASON_DIR_INVALID and "SECRET" not in _all_text(r)
        assert sorted(hook.opened) == sorted(hook.closed)

    def test_dir_open_oserror_fails_closed(self, world, monkeypatch):
        _put(world)
        real_open = os.open

        def o(path, flags, *a, **k):
            if flags & getattr(os, "O_DIRECTORY", 0):
                raise OSError(errno.EACCES, "SECRET")
            return real_open(path, flags, *a, **k)

        monkeypatch.setattr(svc.os, "open", o)
        assert _run(world, _list()).reason_code == REASON_DIR_INVALID

    @needs_proc
    def test_proc_realpath_mismatch_fails_closed(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: str(world["outside"]))
        assert _run(world, _list()).reason_code == REASON_DIR_INVALID

    @needs_proc
    def test_proc_realpath_inside_repo_is_inside_repo(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "_fd_realpath", lambda fd: str(world["repo"] / "x"))
        assert _run(world, _list()).reason_code == REASON_DIR_INSIDE_REPO

    @needs_proc
    def test_fd_realpath_helper_returns_real_path(self, world):
        fd = os.open(world["data"], os.O_RDONLY)
        try:
            assert svc._fd_realpath(fd) == str(world["data"].resolve())
        finally:
            os.close(fd)

    def test_fd_realpath_unavailable_is_none(self, monkeypatch):
        monkeypatch.setattr(svc.os, "readlink", lambda p: (_ for _ in ()).throw(OSError(errno.ENOENT, "x")))
        assert svc._fd_realpath(3) is None


class TestFspathNormalisation:
    class _Weird:
        def __init__(self, fn):
            self._fn = fn

        def __fspath__(self):
            return self._fn()

    def _boomed(self, world, monkeypatch, op_req, **kw):
        _put(world)
        with monkeypatch.context() as m:
            _boom_fs(m)
            return svc.run_local_lookup(op_req(), **{"environ": {ENV: str(world["data"])}, "now": NOW, **kw})

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("field", ["cwd", "repo_root"])
    def test_fspath_returning_bytes_is_bad_request(self, world, monkeypatch, op_req, field):
        r = self._boomed(world, monkeypatch, op_req, **{field: self._Weird(lambda: b"/tmp")})
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("field", ["cwd", "repo_root"])
    @pytest.mark.parametrize("exc", [OSError("SECRETX"), ValueError("SECRETX"), RuntimeError("SECRETX"), ZeroDivisionError()])
    def test_fspath_raising_is_bad_request_without_leak(self, world, monkeypatch, op_req, field, exc):
        def boom():
            raise exc
        r = self._boomed(world, monkeypatch, op_req, **{field: self._Weird(boom)})
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST) and "SECRETX" not in _all_text(r)

    @pytest.mark.parametrize("field", ["cwd", "repo_root"])
    def test_fspath_is_called_once_and_value_reused(self, world, field):
        """第二次呼叫會回 bytes：若實作重複呼叫 fspath，就會在後面炸掉或改變行為。"""
        _put(world)
        calls = []
        good = str(world["cwd"] if field == "cwd" else world["repo"])

        def fn():
            calls.append(1)
            return good if len(calls) == 1 else b"/changed"
        r = svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now=NOW,
                                 **{"repo_root": world["repo"], "cwd": world["cwd"], field: self._Weird(fn)})
        assert r.ok is True and len(calls) == 1

    def test_fspath_rejected_before_platform_gate(self, world):
        r = svc.run_local_lookup(_list(), environ={}, os_name="nt", cwd=self._Weird(lambda: b"x"))
        assert r.reason_code == REASON_BAD_REQUEST


class TestFdRealpathHostileReadlink:
    """`os.readlink` 回傳／行為異常 → `_fd_realpath` 回 None 或讓呼叫端 fail closed（dir_invalid），不 raise、不漏 fd。"""

    @staticmethod
    def _fd_count():
        return len(os.listdir("/proc/self/fd"))

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("label,behaviour", [
        ("bytes", lambda p: b"/tmp"),
        ("int", lambda p: 7),
        ("none", lambda p: None),
        ("value_error", lambda p: (_ for _ in ()).throw(ValueError("SECRETX"))),
        ("os_error", lambda p: (_ for _ in ()).throw(OSError(errno.EIO, "SECRETX"))),
        ("nul_string", lambda p: "/tmp/a\x00b"),
        ("empty_string", lambda p: ""),
        ("path_object", lambda p: Path("/tmp")),
    ])
    def test_hostile_readlink_fails_closed_without_leaking_fds(self, world, monkeypatch, op_req, label, behaviour):
        _put(world)
        opened, closed = [], []
        real_open, real_close, real_readlink = os.open, os.close, os.readlink

        def o(*a, **k):
            fd = real_open(*a, **k)
            opened.append(fd)
            return fd

        def readlink(path, *a, **k):
            if str(path).startswith("/proc/self/fd/"):
                return behaviour(path)
            return real_readlink(path, *a, **k)

        monkeypatch.setattr(svc.os, "open", o)
        monkeypatch.setattr(svc.os, "close", lambda fd: (closed.append(fd), real_close(fd))[1])
        monkeypatch.setattr(svc.os, "readlink", readlink)
        before = self._fd_count()
        r = _run(world, op_req())
        assert (r.ok, r.reason_code, r.filenames, r.vm) == (False, REASON_DIR_INVALID, (), None), label
        assert opened and sorted(opened) == sorted(closed)
        assert self._fd_count() == before
        assert "SECRETX" not in _all_text(r)
        assert str(world["data"]) not in _all_text(r) and "/tmp" not in _all_text(r)      # 路徑不外洩

    @pytest.mark.parametrize("label,behaviour,expected", [
        ("bytes", lambda p: b"/tmp", None), ("int", lambda p: 7, None), ("none", lambda p: None, None),
        ("value_error", lambda p: (_ for _ in ()).throw(ValueError("x")), None),
        ("os_error", lambda p: (_ for _ in ()).throw(OSError(errno.ENOENT, "x")), None),
        ("str", lambda p: "/some/where", "/some/where"),
        ("path_object", lambda p: Path("/tmp"), None),
        ("permission_error", lambda p: (_ for _ in ()).throw(PermissionError(errno.EACCES, "x")), None),
        ("nul_string_not_judged_here", lambda p: "/tmp/\x00x", "/tmp/\x00x"),    # helper 不驗內容；呼叫端比對 ctrl 而 fail closed
        ("empty_string_not_judged_here", lambda p: "", ""),
    ])
    def test_helper_contract(self, monkeypatch, label, behaviour, expected):
        monkeypatch.setattr(svc.os, "readlink", behaviour)
        assert svc._fd_realpath(3) == expected

    def test_docstring_no_longer_claims_raising(self):
        doc = svc._fd_realpath.__doc__ or ""
        assert "永不 raise" in doc and "str" in doc and "fail closed" in doc

    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_unexpected_exception_type_is_never_success_and_never_leaks_the_dir_fd(self, world, monkeypatch, op_req):
        """helper 只吞 OSError／ValueError；其他例外型別如實拋出（程式錯誤），**不得**被偽裝成 ok、且目錄 fd 必須由 finally 關閉。"""
        _put(world)
        real_readlink = os.readlink

        def readlink(path, *a, **k):
            if str(path).startswith("/proc/self/fd/"):
                raise RuntimeError("SECRETX")
            return real_readlink(path, *a, **k)

        monkeypatch.setattr(svc.os, "readlink", readlink)
        before = self._fd_count()
        with pytest.raises(RuntimeError):
            _run(world, op_req())
        assert self._fd_count() == before


class TestHardLinks:
    def test_hardlink_to_repo_file_rejected(self, world):
        target = world["repo"] / "secret.csv"
        target.write_bytes(_csv())
        os.link(target, world["data"] / "h.csv")
        r = _run(world, _query("h.csv"))
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_FILE_INVALID, None)

    def test_two_names_in_controlled_dir_both_rejected(self, world):
        _put(world, "a.csv")
        os.link(world["data"] / "a.csv", world["data"] / "b.csv")
        assert _run(world, _query("a.csv")).reason_code == REASON_FILE_INVALID
        assert _run(world, _query("b.csv")).reason_code == REASON_FILE_INVALID

    def test_single_link_still_fine(self, world):
        _put(world)
        assert _run(world, _query()).ok is True

    def test_hardlink_rejection_happens_before_size_check(self, world):
        target = world["repo"] / "big.csv"
        target.write_bytes(b"x" * (MAX_FILE_BYTES + 5))
        os.link(target, world["data"] / "h.csv")
        assert _run(world, _query("h.csv")).reason_code == REASON_FILE_INVALID


class TestListFiltersHardLinks:
    def test_hardlinked_files_not_listed_so_listed_implies_queryable(self, world):
        target = world["repo"] / "secret.csv"
        target.write_bytes(_csv())
        os.link(target, world["data"] / "h.csv")
        _put(world, "a.csv")
        os.link(world["data"] / "a.csv", world["data"] / "b.csv")
        _put(world, "solo.csv")
        r = _run(world, _list())
        assert r.filenames == ("solo.csv",)
        for n in r.filenames:
            assert _run(world, _query(n)).ok is True

    def test_every_listed_name_is_queryable_or_parse_failed_never_file_invalid(self, world):
        for n in ("ok.csv", "x .csv", "COM10.csv"):
            _put(world, n)
        for n in _run(world, _list()).filenames:
            assert _run(world, _query(n)).reason_code is None

    def test_entry_stat_failure_skips_only_that_entry(self, world, monkeypatch):
        _put(world, "good.csv")
        _put(world, "bad.csv")
        real_scandir = os.scandir

        class _Entry:
            def __init__(self, e):
                self._e, self.name = e, e.name

            def is_file(self, follow_symlinks=True):
                return self._e.is_file(follow_symlinks=follow_symlinks)

            def stat(self, follow_symlinks=True):
                if self.name == "bad.csv":
                    raise OSError(errno.EIO, "SECRET")
                return self._e.stat(follow_symlinks=follow_symlinks)

        class _Ctx:
            def __enter__(self):
                self._it = real_scandir(world["data"])
                return (_Entry(e) for e in self._it.__enter__())

            def __exit__(self, *a):
                return self._it.__exit__(*a)

        monkeypatch.setattr(svc.os, "scandir", lambda p: _Ctx())
        r = _run(world, _list())
        assert r.filenames == ("good.csv",) and "SECRET" not in _all_text(r)


class TestHostedViaRepoRoot:
    @pytest.mark.parametrize("op_req", [_list, _query])
    def test_repo_root_under_hosted_prefix(self, world, op_req):
        _put(world)
        assert _run(world, op_req(), repo_root="/mount/src/app").reason_code == REASON_HOSTED_RUNTIME

    def test_resolved_repo_root_symlink_counts(self, world, monkeypatch):
        zone = world["tmp"] / "hostedzone"
        (zone / "repo").mkdir(parents=True)
        link = world["tmp"] / "repo_link"
        link.symlink_to(zone / "repo", target_is_directory=True)
        monkeypatch.setattr(svc, "HOSTED_CWD_PREFIXES", (str(zone),))
        assert not str(link).startswith(str(zone))
        assert _run(world, _list(), repo_root=link).reason_code == REASON_HOSTED_RUNTIME

    def test_resolved_cwd_symlink_counts(self, world, monkeypatch):
        zone = world["tmp"] / "hostedzone"
        (zone / "cwd").mkdir(parents=True)
        link = world["tmp"] / "cwd_link"
        link.symlink_to(zone / "cwd", target_is_directory=True)
        monkeypatch.setattr(svc, "HOSTED_CWD_PREFIXES", (str(zone),))
        assert _run(world, _list(), cwd=link).reason_code == REASON_HOSTED_RUNTIME

    def test_proof_failures_still_win_over_hosted(self, world):
        r = _run(world, _list(_proof(bind="0.0.0.0")), repo_root="/mount/src/app")
        assert r.reason_code == REASON_BIND_NOT_LOOPBACK


class TestRequestAndInjectionTypes:
    def test_duck_typed_proof_is_bad_request(self, world):
        from types import SimpleNamespace
        _put(world)
        for op_req in (_list, _query):
            req = op_req()
            object.__setattr__(req, "proof", SimpleNamespace(bind_address="127.0.0.1", headers_present=True,
                                                             request_host="localhost", proxy_header_names=()))
            r = _run(world, req)
            assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)

    def test_object_new_request_without_fields_is_bad_request_not_raise(self, world):
        r = _run(world, object.__new__(LocalLookupRequest))
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)
        req = object.__new__(LocalLookupRequest)
        object.__setattr__(req, "op", OP_LIST)                       # 缺 proof
        r = _run(world, req)
        assert (r.op, r.reason_code) == (OP_LIST, REASON_BAD_REQUEST)

    def test_object_new_proof_is_bad_request(self, world):
        req = _list()
        object.__setattr__(req, "proof", object.__new__(LocalProof))
        assert _run(world, req).reason_code == REASON_BAD_REQUEST

    def test_str_subclass_cannot_impersonate_loopback(self, world):
        class SS(str):
            pass
        _put(world)
        r = _run(world, _list(_proof(bind=SS("127.0.0.1"))))
        assert r.reason_code == REASON_BIND_NOT_LOOPBACK
        r = _run(world, _list(_proof(host=SS("localhost"))))
        assert r.reason_code == REASON_HOST_NOT_LOOPBACK
        assert _run(world, _list(_proof(bind=SS("127.0.0.1"), host=SS("::1")))).ok is False

    @pytest.mark.parametrize("op_req", [_list, _query])
    @pytest.mark.parametrize("kw", [
        dict(environ=[("UI2_LOCAL_OHLCV_DIR", "/x")]), dict(environ="UI2_LOCAL_OHLCV_DIR"),
        dict(environ=type("D", (), {"get": lambda self, k, d=None: "/x"})()),
        dict(cwd=123), dict(cwd=b"/tmp"), dict(cwd=object()), dict(cwd=["/tmp"]),
        dict(repo_root=123), dict(repo_root=b"/tmp"), dict(repo_root=object()),
        dict(now="2026-07-01"), dict(now=12345), dict(now=datetime(2026, 7, 1, 2, 0)),
        dict(now=date(2026, 7, 1)),
    ])
    def test_wrong_injection_types_fail_closed_without_raising(self, world, monkeypatch, op_req, kw):
        _put(world)
        with monkeypatch.context() as m:
            _boom_fs(m)
            r = svc.run_local_lookup(op_req(), **{"environ": {ENV: str(world["data"])}, **kw})
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)

    def test_pathlike_cwd_and_repo_root_are_accepted(self, world):
        _put(world)
        r = svc.run_local_lookup(_list(), environ={ENV: str(world["data"])}, now=NOW, repo_root=world["repo"],
                                 cwd=str(world["cwd"]))
        assert r.ok is True

    def test_list_and_query_treat_bad_now_identically(self, world):
        _put(world)
        a = _run(world, _list(), now="x")                           # type: ignore[arg-type]
        b = _run(world, _query(), now="x")                          # type: ignore[arg-type]
        assert a.reason_code == b.reason_code == REASON_BAD_REQUEST


# ═══ 7. 靜態守衛（AST／grep）═══════════════════════════════════════════
def _tree() -> ast.Module:
    return ast.parse(SVC_PATH.read_text(encoding="utf-8"))


class TestStaticGuards:
    ALLOWED_STDLIB = {"__future__", "ntpath", "os", "stat", "collections.abc", "datetime", "pathlib",
                      "csv", "dataclasses"}                      # R23.122：csv＝表頭第一行切欄；dataclasses.replace＝TWSE 路徑換掉 L0 內建口徑限制句
    ALLOWED_PROJECT_PREFIXES = ("shared.",)
    ALLOWED_PROJECT_MODULES = {
        "src.compute.strategy.stock_research_facts",
        "src.data.stock.stock_latest_ohlcv",
        "src.data.stock.stock_local_ohlcv",
        "src.services.stock_research_evidence_adapter",     # R23.94 U1：唯一核准的 L3→L3 引用（證據 adapter；只許 public 符號）
        "src.data.stock.twse_daily_ohlcv",                  # R23.122：L3→L1，僅 `parse_twse_daily_ohlcv_csv`（精確符號由 TestTwse11549HeaderDispatch 鎖定）
        "src.services.stock_research_source_adapter",       # R23.122：L3→L3，僅 `assemble_twse_source_facts`（精確符號由 TestTwse11549HeaderDispatch 鎖定）
    }

    def _imports(self):
        out = []
        for node in ast.walk(_tree()):
            if isinstance(node, ast.Import):
                out += [(a.name, None) for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                assert node.level == 0
                out += [(node.module, a.name) for a in node.names]
        return out

    def test_imports_are_whitelisted_and_never_private(self):
        for mod, name in self._imports():
            assert mod is not None
            ok = (mod in self.ALLOWED_STDLIB or mod in self.ALLOWED_PROJECT_MODULES
                  or mod.startswith(self.ALLOWED_PROJECT_PREFIXES))
            assert ok, mod
            assert name is None or not name.startswith("_"), (mod, name)

    @pytest.mark.parametrize("banned", ["streamlit", "requests", "logging", "app", "app_ui2", "src.ui", "src.ui2",
                                        "src.ui_v2", "urllib", "http", "socket", "subprocess", "shutil",
                                        "tempfile", "pickle", "sqlite3"])
    def test_banned_modules_not_imported(self, banned):
        for mod, _ in self._imports():
            assert mod != banned and not mod.startswith(banned + "."), mod

    def test_no_print_open_or_write_apis(self):
        banned_calls = {"print", "open", "exec", "eval", "__import__", "input"}
        banned_attrs = {"write_text", "write_bytes", "unlink", "remove", "rename", "mkdir", "makedirs", "rmdir",
                        "write", "replace", "touch", "symlink", "truncate", "ftruncate", "chmod", "chown",
                        "system", "popen", "urlopen", "environ"}
        for node in ast.walk(_tree()):
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name):
                    assert f.id not in banned_calls, f.id
                if isinstance(f, ast.Attribute):
                    assert f.attr not in banned_attrs - {"environ"}, f.attr
        # os.environ 只允許作為預設值讀取（不寫入）：不得出現指派或 putenv
        src = SVC_PATH.read_text(encoding="utf-8")
        for bad in ("putenv", "os.environ[", "os.environ.update", "os.environ.setdefault"):
            assert bad not in src

    def test_os_open_is_read_only(self):
        assert "O_WRONLY" not in SVC_PATH.read_text(encoding="utf-8")
        assert "O_RDWR" not in SVC_PATH.read_text(encoding="utf-8")
        assert "O_CREAT" not in SVC_PATH.read_text(encoding="utf-8")
        assert "O_TRUNC" not in SVC_PATH.read_text(encoding="utf-8")

    def test_module_level_has_no_side_effects_or_mutable_state(self):
        allowed_value_calls = {"frozenset", "timezone", "timedelta", "getattr"}
        for node in _tree().body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
                continue
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                continue                                              # docstring
            assert isinstance(node, (ast.Assign, ast.AnnAssign)), ast.dump(node)[:80]
            frozen_args = {id(a) for sub in ast.walk(node) if isinstance(sub, ast.Call)
                           and isinstance(sub.func, ast.Name) and sub.func.id == "frozenset" for a in sub.args}
            for sub in ast.walk(node):
                if id(sub) in frozen_args:
                    continue                                          # frozenset({...})：不可變
                assert not isinstance(sub, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)), \
                    ast.dump(node)[:80]
                if isinstance(sub, ast.Call):
                    assert isinstance(sub.func, ast.Name) and sub.func.id in allowed_value_calls, ast.dump(sub)[:80]

    def test_no_global_statement_and_no_cache_decorators(self):
        for node in ast.walk(_tree()):
            assert not isinstance(node, (ast.Global, ast.Nonlocal))
            if isinstance(node, ast.FunctionDef):
                for d in node.decorator_list:
                    assert "cache" not in ast.dump(d).lower()

    def test_public_signature(self):
        import inspect
        sig = inspect.signature(svc.run_local_lookup)
        names = list(sig.parameters)
        assert names == ["request", "environ", "now", "repo_root", "cwd", "os_name"]
        assert all(sig.parameters[n].kind is inspect.Parameter.KEYWORD_ONLY for n in names[1:])

    def test_basis_verified_literal_false_in_source(self):
        """R23.123 守衛替換：保留「basis_verified 只准 False」；`source_user_declared=True` 鎖定留給舊式（本機英文歷史 CSV）分支；
        `source_user_declared=False` **只允許**精確 11 欄 11549 分支（`_assemble_twse`）的兩個呼叫點（結果卡 VM、證據），其餘任何位置／變數／表達式一律違規。"""
        src = SVC_PATH.read_text(encoding="utf-8")
        assert "basis_verified=False" in src and "basis_verified=True" not in src
        assert "fetched_at=None" in src
        for bad in ("st_mtime", "getmtime", "date.today(", "datetime.now()", "datetime.utcnow", "time.time"):
            assert bad not in src, bad
        tree = _tree()
        fn_of: dict[int, str] = {}
        for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            for sub in ast.walk(fn):
                fn_of.setdefault(id(sub), fn.name)
        sites, verified_kw = [], []
        for c in (x for x in ast.walk(tree) if isinstance(x, ast.Call)):
            for kw in c.keywords:
                if kw.arg == "source_user_declared":
                    assert isinstance(kw.value, ast.Constant) and type(kw.value.value) is bool, ast.unparse(kw)   # 不接受變數／表達式
                    sites.append((fn_of.get(id(c)), ast.unparse(c.func), kw.value.value))
                if kw.arg == "basis_verified":
                    verified_kw.append((fn_of.get(id(c)), ast.unparse(kw.value)))
        trues = sorted(s_ for s_ in sites if s_[2] is True)
        falses = sorted(s_ for s_ in sites if s_[2] is False)
        assert trues == sorted([("_assemble", "build_stock_research_evidence", True), ("_assemble", "build_local_lookup_result", True),
                                ("_empty_result", "build_local_lookup_result", True)])             # 舊式分支（含失敗空殼）恆為 True
        assert falses == sorted([("_assemble_twse", "build_local_lookup_result", False),
                                 ("_assemble_twse", "build_stock_research_evidence_from_assembly", False),    # False 只在 11549 精確分支……
                                 ("_assemble_finmind", "build_local_lookup_result", False),                    # ……與 R23.136 唯一新增的 FinMind 帳號取得精確分支（VM 與證據兩個站點）
                                 ("_assemble_finmind", "build_stock_research_evidence", False)])
        assert src.count("source_user_declared=False") == 4 and "source_user_declared=True" in src
        assert verified_kw and all(v == "False" for _, v in verified_kw)                              # 任何 basis_verified 關鍵字一律字面 False


# ── 「無 production caller」掃描（R23.65）：唯一合法引用＝repo 根的 app_ui2.py，且以 AST 鎖定形狀 ─────────────────────
SVC_NAME = "stock_local_lookup_service"
#: R23.99：核准的唯一入口＝薄入口 `run_local_lookup_with_research_evidence`（R23.95／R23.96；回傳既有 LocalLookupResponse）。**替換而非放寬**：
#: 舊入口 `run_local_lookup` 在 app_ui2 的任何引用（import／Name／attribute／字串）一律違規（見 OLD_FN_NAME 檢查與 TestApprovedEntryIsTheThinEntry）。
FN_NAME = "run_local_lookup_with_research_evidence"
OLD_FN_NAME = "run_local_lookup"                 # 已被替換的舊入口（app_ui2 不得再引用）
FN_PREFIX = "run_local_lookup"                   # 其他 production 檔的純文字掃描維持舊強度：舊名、with_evidence、薄入口三者皆含此前綴
ENV_NAME = "UI2_LOCAL_OHLCV_DIR"
#: R23.136／R23.137（階段 2）：第二個、且只有第二個旗標字面值。**涵蓋、不是放寬**：同一個 opt-in 函式內、同一種 `os.environ.get("…")` 第一參數形狀、非 docstring 字串常數**恰一個**
#: （與 `ENV_NAME` 的規則逐條相同）；IfExp 注入形狀／唯一入口／唯一 import／run 單一呼叫皆不變。其他任何 production 檔（除 service 外）出現此字串＝違規（見 `scan_production`）。
ENV_FINMIND_NAME = "UI2_LOCAL_FINMIND"
TARGET_MODULE = "src.services.stock_local_lookup_service"
SVC_REL = "src/services/stock_local_lookup_service.py"
APP_UI2_REL = "app_ui2.py"                         # 精確的 repo 相對路徑；不做 basename／glob／前綴比對
OPT_IN_FN = "_read_local_ohlcv_opt_in"
#: 掃描的 production 目錄（遞迴 *.py）；另掃 repo 根的所有 `*.py*` 檔（含 `xapp_ui2.py`、`app_ui2.py.bak`、`app_ui22.py`）。
#: 不掃：tests／docs／scratchpad／data_cache 等非 production 目錄。
PRODUCTION_DIRS = ("src", "shared", "scripts", "infra", "mcp_server", "tools")
_BANNED_DYNAMIC_NAMES = frozenset({"importlib", "__import__", "getattr", "import_module", "eval", "exec", "globals",
                                   "locals", "vars", "compile"})

KIND_MODULE = "module"            # 模組名／函式名引用
KIND_ENV = "env"                  # 環境變數名引用


def production_files(root: Path) -> list[tuple[str, Path]]:
    found: dict[str, Path] = {}
    for base in PRODUCTION_DIRS:
        d = root / base
        if d.is_dir():
            for p in d.rglob("*.py"):
                if p.is_file():
                    found[p.relative_to(root).as_posix()] = p
    for p in root.glob("*.py*"):
        if p.is_file():
            found[p.relative_to(root).as_posix()] = p
    return sorted(found.items())


def check_app_ui2_source(source: str) -> list[tuple[str, str]]:
    """app_ui2.py 的「唯一例外」形狀（AST）；回傳違規清單 [(kind, 訊息)]，空＝合規。

    **只要出現任一名稱（服務模組名／函式名／環境變數名）就走嚴格檢查；完全沒有引用（尚未接線）視為合規。**
    鎖定：恰一個絕對 ImportFrom（module＝TARGET_MODULE、單一 name＝run_local_lookup_with_research_evidence、無 alias）；`run_local_lookup_with_research_evidence` 這個 Name 恰一次 Load、
    且為 `run(..., local_lookup=(run_local_lookup_with_research_evidence if _read_local_ohlcv_opt_in() else None))` 的 IfExp.body；無 attribute／動態取用旁路；
    `UI2_LOCAL_OHLCV_DIR` 在非 docstring 字串常數中恰一個、且為函式 `_read_local_ohlcv_opt_in` 內 `os.environ.get(...)` 的第一個參數。"""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [(KIND_MODULE, "syntax_error")]
    if not any(x in source for x in (SVC_NAME, FN_PREFIX, ENV_NAME, ENV_FINMIND_NAME)):
        return []                                  # 尚未接線（整合前的狀態）：沒有任何引用 → 沒有東西要鎖
    out: list[tuple[str, str]] = []
    parents: dict[ast.AST, ast.AST] = {}
    for n in ast.walk(tree):
        for c in ast.iter_child_nodes(n):
            parents[c] = n
    doc_ids: set[int] = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            f = n.body[0]
            if isinstance(f, ast.Expr) and isinstance(f.value, ast.Constant) and isinstance(f.value.value, str):
                doc_ids.add(id(f.value))

    # 1) imports
    approved = 0
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if SVC_NAME in a.name or a.name.split(".")[0] in _BANNED_DYNAMIC_NAMES:
                    out.append((KIND_MODULE, f"import:{a.name}"))
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            names = [a.name for a in n.names]
            touches = (SVC_NAME in mod or mod.split(".")[0] in _BANNED_DYNAMIC_NAMES
                       or any(SVC_NAME in x or x in (FN_NAME, OLD_FN_NAME) or x in _BANNED_DYNAMIC_NAMES for x in names))
            if not touches:
                continue
            if (n.level == 0 and mod == TARGET_MODULE and len(n.names) == 1 and n.names[0].name == FN_NAME
                    and n.names[0].asname is None):
                approved += 1
            else:
                out.append((KIND_MODULE, "importfrom_not_the_exact_exception"))
    if approved != 1:
        out.append((KIND_MODULE, f"approved_import_count={approved}"))

    # 2) attribute／動態取用旁路、字串常數（含：舊入口 `run_local_lookup` 的任何形式引用＝違規；R23.99「替換而非放寬」）
    env_consts = []
    fm_consts = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and (n.attr in (FN_NAME, OLD_FN_NAME, SVC_NAME) or n.attr in _BANNED_DYNAMIC_NAMES):
            out.append((KIND_MODULE, f"attribute:{n.attr}"))
        elif isinstance(n, ast.Name) and (n.id == SVC_NAME or n.id == OLD_FN_NAME or n.id in _BANNED_DYNAMIC_NAMES):
            out.append((KIND_MODULE, f"name:{n.id}"))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc_ids:
            if FN_PREFIX in n.value or SVC_NAME in n.value:                 # 前綴家族（舊名／with_evidence／薄入口／任何含 `run_local_lookup` 的字串）全擋＝與舊版同強度
                out.append((KIND_MODULE, "string_constant_names_the_service"))
            if re.search(r"\brun_local_lookup\b", n.value):               # 舊入口名（以字界比對，僅用來給出更精確的原因碼）
                out.append((KIND_MODULE, "string_constant_names_the_old_entry"))
            if ENV_NAME in n.value:
                env_consts.append(n)
            if ENV_FINMIND_NAME in n.value:
                fm_consts.append(n)

    # 3) run_local_lookup_with_research_evidence 的 Name：恰一次 Load，且在核准的條件式注入位置
    fn_names = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == FN_NAME]
    if any(not isinstance(n.ctx, ast.Load) for n in fn_names):
        out.append((KIND_MODULE, "run_local_lookup_rebound"))
    loads = [n for n in fn_names if isinstance(n.ctx, ast.Load)]
    run_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "run"]
    if len(run_calls) != 1:
        out.append((KIND_MODULE, f"run_call_count={len(run_calls)}"))
    if len(loads) != 1:
        out.append((KIND_MODULE, f"run_local_lookup_load_count={len(loads)}"))
    else:
        nm = loads[0]
        ifx = parents.get(nm)
        kw = parents.get(ifx) if ifx is not None else None
        call = parents.get(kw) if kw is not None else None
        stmt = parents.get(call) if call is not None else None
        shape_ok = (
            isinstance(ifx, ast.IfExp) and ifx.body is nm
            and isinstance(ifx.orelse, ast.Constant) and ifx.orelse.value is None
            and isinstance(ifx.test, ast.Call) and isinstance(ifx.test.func, ast.Name) and ifx.test.func.id == OPT_IN_FN
            and not ifx.test.args and not ifx.test.keywords
            and isinstance(kw, ast.keyword) and kw.arg == "local_lookup" and kw.value is ifx
            and isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "run"
            and isinstance(stmt, ast.Expr) and isinstance(parents.get(stmt), ast.Module))
        if not shape_ok:
            out.append((KIND_MODULE, "run_local_lookup_not_in_the_approved_conditional_injection"))

    # 4) 環境變數字面值（兩個旗標各自）：非 docstring 的字串常數中**各恰一個**，且各是 `_read_local_ohlcv_opt_in` 內 os.environ.get 的第一個參數
    for const_name, consts, kind_label in ((ENV_NAME, env_consts, "env_literal"), (ENV_FINMIND_NAME, fm_consts, "finmind_env_literal")):
        if len(consts) != 1:
            out.append((KIND_ENV, f"{kind_label}_count={len(consts)}"))
        for c in consts[:1]:
            call = parents.get(c)
            fn = call
            while fn is not None and not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn = parents.get(fn)
            ok = (c.value == const_name and isinstance(call, ast.Call) and call.args and call.args[0] is c
                  and len(call.args) <= 2 and not call.keywords
                  and isinstance(call.func, ast.Attribute) and call.func.attr == "get"
                  and isinstance(call.func.value, ast.Attribute) and call.func.value.attr == "environ"
                  and isinstance(call.func.value.value, ast.Name) and call.func.value.value.id == "os"
                  and isinstance(fn, ast.FunctionDef) and fn.name == OPT_IN_FN and isinstance(parents.get(fn), ast.Module))
            if not ok:
                out.append((KIND_ENV, f"{kind_label}_not_os_environ_get_in_the_opt_in_function"))
    opt_defs = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == OPT_IN_FN]
    if len(opt_defs) != 1:
        out.append((KIND_MODULE, f"opt_in_function_count={len(opt_defs)}"))
    return out


def scan_production(root: Path) -> list[tuple[str, str, str]]:
    """對 `root` 做 production 掃描；回傳 [(repo 相對路徑, kind, 訊息)]，空＝合規。
    除精確等於 `app_ui2.py` 者外，其他 production 檔對 SVC_NAME／FN_NAME／ENV_NAME 全面禁止（純文字比對，連註解字串都算）。"""
    hits: list[tuple[str, str, str]] = []
    for rel, path in production_files(root):
        if rel == SVC_REL:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if rel == APP_UI2_REL:
            hits += [(rel, k, m) for k, m in check_app_ui2_source(text)]
            continue
        for name, kind in ((SVC_NAME, KIND_MODULE), (FN_PREFIX, KIND_MODULE), (ENV_NAME, KIND_ENV), (ENV_FINMIND_NAME, KIND_ENV)):
            if name in text:
                hits.append((rel, kind, name))
    return hits


GOOD_APP_UI2 = '''"""docstring 內提到 UI2_LOCAL_OHLCV_DIR、UI2_LOCAL_FINMIND 與 run_local_lookup_with_research_evidence 不算引用。"""
import os

import streamlit as st

from src.services.connection_diag_service import run_connection_check
from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence  # noqa: E402
from src.ui2.shell import run


def _read_local_ohlcv_opt_in() -> bool:
    """opt-in：環境變數 `UI2_LOCAL_OHLCV_DIR` 已設且非空，或 `UI2_LOCAL_FINMIND` 為 "1" 才開。"""
    try:
        v = os.environ.get("UI2_LOCAL_OHLCV_DIR")
        if v is not None and v != "":
            return True
        return os.environ.get("UI2_LOCAL_FINMIND") == "1"
    except Exception:
        return False


run(diag_check=run_connection_check, lookup_input=False,
    local_lookup=(run_local_lookup_with_research_evidence if _read_local_ohlcv_opt_in() else None))
'''


def _mk_root(tmp_path: Path, files: dict[str, str]) -> Path:
    root = tmp_path / "fakeroot"
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    root.mkdir(exist_ok=True)
    return root


def _variant(old: str, new: str) -> str:
    assert GOOD_APP_UI2.count(old) == 1, old
    return GOOD_APP_UI2.replace(old, new)


class TestNoProductionCaller:
    def test_no_production_module_imports_it(self):
        hits = [h for h in scan_production(ROOT) if h[1] == KIND_MODULE]
        assert hits == []

    def test_env_var_name_not_referenced_by_other_production_code(self):
        hits = [h for h in scan_production(ROOT) if h[1] == KIND_ENV]
        assert hits == []

    def test_the_real_app_ui2_if_present_is_exactly_the_approved_shape(self):
        p = ROOT / APP_UI2_REL
        if p.exists():
            assert check_app_ui2_source(p.read_text(encoding="utf-8")) == []

    def test_workflows_and_export_script_do_not_reference_it(self):
        paths = list((ROOT / ".github" / "workflows").glob("*")) + [ROOT / "scripts" / "export_stock_db.py"]
        assert (ROOT / "scripts" / "export_stock_db.py").exists()
        for p in paths:
            if p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")
                assert SVC_NAME not in text and FN_PREFIX not in text, p.name
                assert ENV_NAME not in text, p.name

    # ── 負控：對 tmp 根餵入變體，證明檢查「必紅」（不改真檔）──────────────────────────
    def test_control_good_shape_passes(self, tmp_path):
        assert check_app_ui2_source(GOOD_APP_UI2) == []
        assert scan_production(_mk_root(tmp_path, {APP_UI2_REL: GOOD_APP_UI2})) == []

    def test_control_unwired_app_ui2_is_compliant_but_any_mention_triggers_the_strict_shape(self):
        unwired = 'import os\n\nrun(local_lookup=None)\n'
        assert check_app_ui2_source(unwired) == []
        assert check_app_ui2_source(unwired + "# comment only\n") == []
        assert check_app_ui2_source(unwired + "X = 'run_local_lookup_with_research_evidence'\n") != []

    def test_control_service_file_itself_is_exempt_but_only_at_its_exact_path(self, tmp_path):
        body = f"{FN_NAME} {ENV_NAME} {SVC_NAME}\n"
        assert scan_production(_mk_root(tmp_path, {SVC_REL: body})) == []
        other = _mk_root(tmp_path / "b", {"src/services/other/stock_local_lookup_service.py": body})
        assert scan_production(other) != []

    @pytest.mark.parametrize("label,files", [
        ("extra_caller_in_src", {APP_UI2_REL: GOOD_APP_UI2, "src/other.py": f"from {TARGET_MODULE} import {FN_NAME}\n"}),
        ("extra_caller_in_shared", {APP_UI2_REL: GOOD_APP_UI2, "shared/x.py": f"x = '{SVC_NAME}'\n"}),
        ("extra_caller_in_scripts", {APP_UI2_REL: GOOD_APP_UI2, "scripts/x.py": f"y = {FN_NAME}\n"}),
        ("extra_caller_in_root_app_py", {APP_UI2_REL: GOOD_APP_UI2, "app.py": f"from {TARGET_MODULE} import {FN_NAME}\n"}),
        ("extra_env_reader_elsewhere", {APP_UI2_REL: GOOD_APP_UI2, "src/y.py": f"import os\nos.environ.get('{ENV_NAME}')\n"}),
        ("env_name_in_a_comment_elsewhere", {APP_UI2_REL: GOOD_APP_UI2, "src/z.py": f"# {ENV_NAME}\n"}),
        ("finmind_env_reader_elsewhere", {APP_UI2_REL: GOOD_APP_UI2, "src/y2.py": f"import os\nos.environ.get('{ENV_FINMIND_NAME}')\n"}),   # R23.137
        ("finmind_env_name_in_a_comment_elsewhere", {APP_UI2_REL: GOOD_APP_UI2, "src/ui2/z2.py": f"# {ENV_FINMIND_NAME}\n"}),
        ("finmind_env_name_in_a_root_script", {APP_UI2_REL: GOOD_APP_UI2, "app.py": f"X = '{ENV_FINMIND_NAME}'\n"}),
        # 路徑必須精確等於 app_ui2.py：下列「同 basename／近似名」一律當違規
        ("xapp_ui2_at_root", {"xapp_ui2.py": GOOD_APP_UI2}),
        ("app_ui22_at_root", {"app_ui22.py": GOOD_APP_UI2}),
        ("app_ui2_py_bak_at_root", {"app_ui2.py.bak": GOOD_APP_UI2}),
        ("app_ui2_in_src_subdir", {"src/sub/app_ui2.py": GOOD_APP_UI2}),
        ("app_ui2_in_scripts_subdir", {"scripts/app_ui2.py": GOOD_APP_UI2}),
        ("app_ui2_in_tools_subdir", {"tools/sub/app_ui2.py": GOOD_APP_UI2}),
        ("app_ui2_in_infra_subdir", {"infra/app_ui2.py": GOOD_APP_UI2}),
        ("real_one_plus_a_copy_elsewhere", {APP_UI2_REL: GOOD_APP_UI2, "src/ui2/app_ui2.py": GOOD_APP_UI2}),
    ])
    def test_control_path_and_other_file_violations_turn_red(self, tmp_path, label, files):
        assert scan_production(_mk_root(tmp_path, files)) != [], label

    @pytest.mark.parametrize("label,source", [
        ("alias", _variant("import run_local_lookup_with_research_evidence  #", "import run_local_lookup_with_research_evidence as x  #").replace("run_local_lookup_with_research_evidence if", "x if")),
        ("multi_symbol", _variant("import run_local_lookup_with_research_evidence  #", "import run_local_lookup_with_research_evidence, other  #")),
        ("star_import", _variant("import run_local_lookup_with_research_evidence  #", "import *  #")),
        ("relative_import", _variant("from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence",
                                     "from .services.stock_local_lookup_service import run_local_lookup_with_research_evidence")),
        ("relative_import_with_the_same_module_text",
         _variant("from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence",
                  "from .src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence")),
        ("wrong_module_same_name", _variant("from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence",
                                            "from src.services.other import run_local_lookup_with_research_evidence")),
        ("second_import_statement", GOOD_APP_UI2 + f"\nfrom {TARGET_MODULE} import {FN_NAME}\n"),
        ("no_import_at_all", _variant("from src.services.stock_local_lookup_service import run_local_lookup_with_research_evidence  # noqa: E402\n", "")),
        ("second_env_literal_in_another_function",
         GOOD_APP_UI2 + "\ndef _other():\n    return os.environ.get('UI2_LOCAL_OHLCV_DIR')\n"),
        ("second_env_literal_plain_assignment", GOOD_APP_UI2 + "\nX = 'UI2_LOCAL_OHLCV_DIR'\n"),
        ("env_literal_via_getenv", _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.getenv("UI2_LOCAL_OHLCV_DIR")')),
        ("env_literal_only_in_docstring_valid_one_missing",
         _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.get("UI2_" + "LOCAL_OHLCV_DIR")')),
        ("env_literal_not_first_argument", _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.get("X", "UI2_LOCAL_OHLCV_DIR")')),
        ("env_literal_in_wrong_function", _variant("def _read_local_ohlcv_opt_in()", "def _other_fn()")),
        ("unconditional_injection", _variant("local_lookup=(run_local_lookup_with_research_evidence if _read_local_ohlcv_opt_in() else None)",
                                             "local_lookup=run_local_lookup_with_research_evidence")),
        ("constant_true_condition", _variant("if _read_local_ohlcv_opt_in() else None", "if True else None")),
        ("other_condition_function", _variant("if _read_local_ohlcv_opt_in() else None", "if _read_diag_flag() else None")),
        ("condition_with_args", _variant("if _read_local_ohlcv_opt_in() else None", "if _read_local_ohlcv_opt_in(1) else None")),
        ("else_branch_not_none", _variant("if _read_local_ohlcv_opt_in() else None", "if _read_local_ohlcv_opt_in() else 0")),
        ("wrong_keyword", _variant("local_lookup=(run_local_lookup_with_research_evidence", "other_kw=(run_local_lookup_with_research_evidence")),
        ("second_name_reference", GOOD_APP_UI2 + f"\n_x = {FN_NAME}\n"),
        ("second_reference_nested_deeper_than_the_approved_one",
         GOOD_APP_UI2 + f"\ndef _f():\n    if True:\n        for _ in []:\n            return [{FN_NAME}]\n"),
        ("env_literal_only_in_another_function_while_opt_in_fn_exists",
         _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.get("X")')
         + "\ndef _other():\n    return os.environ.get('UI2_LOCAL_OHLCV_DIR')\n"),
        ("env_literal_via_setdefault", _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.setdefault("UI2_LOCAL_OHLCV_DIR", "x")')),
        ("env_literal_via_pop", _variant('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.pop("UI2_LOCAL_OHLCV_DIR")')),
        ("attribute_chain_bypass_without_naming_the_module_in_an_import",
         GOOD_APP_UI2 + f"\nfrom src import services\nservices.{SVC_NAME}.{FN_NAME}\n"),
        ("obfuscated_getattr", GOOD_APP_UI2 + "\ngetattr(object(), 'run_' + 'local_lookup')\n"),
        ("obfuscated_dunder_import", GOOD_APP_UI2 + "\n__import__('src.services.' + 'stock_' + 'local_lookup_service')\n"),
        ("rebinding", GOOD_APP_UI2 + f"\n{FN_NAME} = None\n"),
        ("second_run_call", GOOD_APP_UI2 + "\nrun(local_lookup=None)\n"),
        ("attribute_bypass", GOOD_APP_UI2 + f"\nimport {TARGET_MODULE} as m\nm.{FN_NAME}\n"),
        ("package_import_bypass", GOOD_APP_UI2 + f"\nfrom src.services import {SVC_NAME}\n"),
        ("getattr_string", GOOD_APP_UI2 + f"\ngetattr(object(), '{FN_NAME}')\n"),
        ("importlib_import_module", GOOD_APP_UI2 + f"\nimport importlib\nimportlib.import_module('{TARGET_MODULE}')\n"),
        ("dunder_import", GOOD_APP_UI2 + f"\n__import__('{TARGET_MODULE}')\n"),
        ("service_name_in_a_string", GOOD_APP_UI2 + f"\nS = '{SVC_NAME}'\n"),
        # ── R23.137：第二個旗標字面值的負控（與 CSV 旗標的每一條逐項對稱；涵蓋、不是放寬）──
        ("finmind_literal_missing_while_wired", _variant('        return os.environ.get("UI2_LOCAL_FINMIND") == "1"', '        return False')),
        ("finmind_second_literal_in_another_function",
         GOOD_APP_UI2 + "\ndef _other():\n    return os.environ.get('UI2_LOCAL_FINMIND')\n"),
        ("finmind_second_literal_plain_assignment", GOOD_APP_UI2 + "\nX = 'UI2_LOCAL_FINMIND'\n"),
        ("finmind_literal_via_getenv", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.getenv("UI2_LOCAL_FINMIND")')),
        ("finmind_literal_concatenated", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.get("UI2_" + "LOCAL_FINMIND")')),
        ("finmind_literal_not_first_argument", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.get("X", "UI2_LOCAL_FINMIND")')),
        ("finmind_literal_via_setdefault", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.setdefault("UI2_LOCAL_FINMIND", "1")')),
        ("finmind_literal_via_pop", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.pop("UI2_LOCAL_FINMIND")')),
        ("finmind_literal_via_subscript_call_shape",
         _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.get("UI2_LOCAL_FINMIND", "1", 1)')),
        ("finmind_literal_with_keyword", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.get("UI2_LOCAL_FINMIND", default="")')),
        ("finmind_literal_in_wrong_function", _variant("def _read_local_ohlcv_opt_in()", "def _other_fn()")),
        ("finmind_literal_only_in_another_function_while_opt_in_fn_exists",
         _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'os.environ.get("X")') + "\ndef _other():\n    return os.environ.get('UI2_LOCAL_FINMIND')\n"),
        ("finmind_read_via_secrets_instead", _variant('os.environ.get("UI2_LOCAL_FINMIND")', 'st.secrets["UI2_LOCAL_FINMIND"]')),
        ("syntax_error", "def broken(:\n"),
        ("docstring_only_mention_is_not_a_valid_reference",
         '"""UI2_LOCAL_OHLCV_DIR run_local_lookup_with_research_evidence stock_local_lookup_service"""\nimport os\n'),
    ])
    def test_control_app_ui2_shape_violations_turn_red(self, tmp_path, label, source):
        assert check_app_ui2_source(source) != [], label
        assert scan_production(_mk_root(tmp_path, {APP_UI2_REL: source})) != [], label

    def test_control_docstring_mentions_are_not_counted_as_the_valid_literal(self):
        """docstring 裡的 UI2_LOCAL_OHLCV_DIR 既不算違規、也不能頂替「恰一個有效字面值」。"""
        only_doc = GOOD_APP_UI2.replace('os.environ.get("UI2_LOCAL_OHLCV_DIR")', 'os.environ.get("X")')
        assert any(k == KIND_ENV for k, _ in check_app_ui2_source(only_doc))
        assert check_app_ui2_source(GOOD_APP_UI2) == []             # GOOD 的 docstring 內有該名稱，仍合規


class TestApprovedEntryIsTheThinEntry:
    """R23.99：app_ui2 的核准注入點由 `run_local_lookup` **替換**為薄入口 `run_local_lookup_with_research_evidence`。
    本類別證明那是「替換」而非「放寬」：舊入口、tuple 旁路入口、新舊並取、別名、跨位置引用一律紅；新入口僅原單一點、無別名才合法。"""

    def test_the_approved_name_is_the_thin_entry_and_it_exists_with_the_same_signature(self):
        assert FN_NAME == "run_local_lookup_with_research_evidence" and OLD_FN_NAME == "run_local_lookup"
        assert FN_PREFIX == OLD_FN_NAME and FN_NAME.startswith(FN_PREFIX) and FN_NAME != OLD_FN_NAME
        assert callable(getattr(svc, FN_NAME)) and callable(getattr(svc, OLD_FN_NAME))
        assert list(_inspect.signature(getattr(svc, FN_NAME)).parameters) == list(_inspect.signature(svc.run_local_lookup).parameters)
        assert f"{TARGET_MODULE}" == f"src.services.{SVC_NAME}"

    def test_the_control_good_source_uses_only_the_thin_entry(self):
        assert check_app_ui2_source(GOOD_APP_UI2) == []
        body = GOOD_APP_UI2.split('"""', 2)[2]                                       # 去掉 docstring
        assert FN_NAME in body and not re.search(r"\brun_local_lookup\b", body)

    OLD_IMPORT = f"from {TARGET_MODULE} import {OLD_FN_NAME}  # noqa: E402\n"
    NEW_IMPORT = f"from {TARGET_MODULE} import {FN_NAME}  # noqa: E402\n"

    @pytest.mark.parametrize("label,source", [
        ("old_entry_replaces_the_new_one", GOOD_APP_UI2.replace(FN_NAME, OLD_FN_NAME)),                     # 原核准形狀換回舊入口
        ("old_import_only_new_name_used", GOOD_APP_UI2.replace(NEW_IMPORT, OLD_IMPORT)),                     # 只 import 舊的、卻用新名（亦必紅）
        ("both_entries_imported_in_two_statements", GOOD_APP_UI2.replace(NEW_IMPORT, NEW_IMPORT + OLD_IMPORT)),
        ("both_entries_imported_in_one_statement",
         GOOD_APP_UI2.replace(NEW_IMPORT, f"from {TARGET_MODULE} import {FN_NAME}, {OLD_FN_NAME}  # noqa: E402\n")),
        ("new_entry_aliased_to_the_old_name",
         GOOD_APP_UI2.replace(NEW_IMPORT, f"from {TARGET_MODULE} import {FN_NAME} as {OLD_FN_NAME}  # noqa: E402\n").replace(
             f"({FN_NAME} if", f"({OLD_FN_NAME} if")),
        ("tuple_side_channel_entry_instead", GOOD_APP_UI2.replace(FN_NAME, "run_local_lookup_with_evidence")),    # 回 tuple 的旁路入口不是核准入口
        ("old_entry_as_an_extra_name_reference", GOOD_APP_UI2 + f"\n_x = {OLD_FN_NAME}\n"),
        ("old_entry_as_an_attribute", GOOD_APP_UI2 + f"\nimport {TARGET_MODULE} as m\nm.{OLD_FN_NAME}\n"),
        ("old_entry_in_a_string", GOOD_APP_UI2 + f"\nS = '{OLD_FN_NAME}'\n"),
        ("prefix_family_string_with_evidence", GOOD_APP_UI2 + "\nS = 'run_local_lookup_with_evidence'\n"),
        ("prefix_family_string_suffix", GOOD_APP_UI2 + "\nS = 'run_local_lookup_x'\n"),
        ("prefix_family_string_prefixed", GOOD_APP_UI2 + "\nS = 'xrun_local_lookup'\n"),
        ("prefix_family_string_infix", GOOD_APP_UI2 + "\nS = 'arun_local_lookupb'\n"),
        ("prefix_family_string_in_a_container", GOOD_APP_UI2 + "\nS = {'k': ['run_local_lookup_x']}\n"),
        ("prefix_family_string_in_an_fstring", GOOD_APP_UI2 + "\nS = f'{1}my_run_local_lookup'\n"),
        ("run_statement_under_if_main", GOOD_APP_UI2.replace(
            f"run(diag_check=run_connection_check, lookup_input=False,\n    local_lookup=({FN_NAME} if _read_local_ohlcv_opt_in() else None))\n",
            f"if __name__ == '__main__':\n    run(diag_check=run_connection_check, lookup_input=False,\n        local_lookup=({FN_NAME} if _read_local_ohlcv_opt_in() else None))\n")),
        ("run_statement_inside_a_function", GOOD_APP_UI2.replace(
            f"run(diag_check=run_connection_check, lookup_input=False,\n    local_lookup=({FN_NAME} if _read_local_ohlcv_opt_in() else None))\n",
            f"def _main():\n    run(diag_check=run_connection_check, lookup_input=False,\n        local_lookup=({FN_NAME} if _read_local_ohlcv_opt_in() else None))\n")),
        ("old_entry_attribute_on_an_unrelated_object", GOOD_APP_UI2 + f"\nimport sys\nsys.{OLD_FN_NAME}\n"),
        ("old_entry_imported_from_an_unrelated_module", GOOD_APP_UI2 + f"\nfrom src.other import {OLD_FN_NAME}\n"),
        ("new_entry_aliased_to_its_own_name", GOOD_APP_UI2.replace(NEW_IMPORT, f"from {TARGET_MODULE} import {FN_NAME} as {FN_NAME}  # noqa: E402\n")),
        ("old_entry_injected_alongside_the_new_one",
         GOOD_APP_UI2.replace(f"local_lookup=({FN_NAME} if", f"local_lookup=({OLD_FN_NAME} if {FN_NAME} else {FN_NAME} if")),
        ("new_entry_second_load", GOOD_APP_UI2 + f"\n_y = {FN_NAME}\n"),
        ("new_entry_unconditional", GOOD_APP_UI2.replace(f"local_lookup=({FN_NAME} if _read_local_ohlcv_opt_in() else None)",
                                                         f"local_lookup={FN_NAME}")),
        ("new_entry_in_the_wrong_keyword", GOOD_APP_UI2.replace(f"local_lookup=({FN_NAME}", f"diag_check=({FN_NAME}")),
        ("new_entry_wrong_module", GOOD_APP_UI2.replace(NEW_IMPORT, f"from src.services.other import {FN_NAME}\n")),
        ("new_entry_relative_import", GOOD_APP_UI2.replace(NEW_IMPORT, f"from .services.{SVC_NAME} import {FN_NAME}\n")),
        ("new_entry_rebound", GOOD_APP_UI2 + f"\n{FN_NAME} = None\n"),
        ("no_import_at_all", GOOD_APP_UI2.replace(NEW_IMPORT, "")),
    ])
    def test_replacement_not_loosening_every_other_shape_turns_red(self, tmp_path, label, source):
        assert source != GOOD_APP_UI2, label                                          # 變體確實改動了夾具
        ast.parse(source)                                                              # 語法合法：紅燈必須來自形狀規則，而不是語法錯誤
        assert ('module', 'syntax_error') not in check_app_ui2_source(source), label
        assert check_app_ui2_source(source) != [], label
        assert scan_production(_mk_root(tmp_path, {APP_UI2_REL: source})) != [], label

    @pytest.mark.parametrize("name", [OLD_FN_NAME, "run_local_lookup_with_evidence", FN_NAME])
    def test_any_other_production_file_mentioning_any_entry_name_turns_red(self, tmp_path, name):
        files = {APP_UI2_REL: GOOD_APP_UI2, "src/other.py": f"# {name}\n"}
        assert scan_production(_mk_root(tmp_path, files)) != []

    def test_the_early_exit_gate_covers_the_whole_prefix_family(self):
        """SF-2：未提到服務模組名／環境變數名、只出現前綴家族字樣時，仍必須走嚴格檢查（不得因為不含完整新名而早退為合規）。"""
        assert check_app_ui2_source("from src.other import run_local_lookup_with_evidence\n") != []
        assert check_app_ui2_source("from src.other import run_local_lookup\n") != []
        assert check_app_ui2_source("x = run_local_lookup\n") != []
        unwired = 'import os\n\nrun(local_lookup=None)\n'
        assert check_app_ui2_source(unwired) == []
        assert check_app_ui2_source(unwired + "X = 'run_local_lookup'\n") != []                 # 舊名字串
        assert check_app_ui2_source(unwired + "X = 'run_local_lookup_with_evidence'\n") != []    # 其他前綴家族成員
        assert check_app_ui2_source(unwired + f"X = '{FN_NAME}'\n") != []
        # 閘門的另兩個觸發條件：只提到服務模組名、只提到環境變數名（不含任何入口名）也必須走嚴格檢查
        assert check_app_ui2_source(f"import {TARGET_MODULE} as m\n") != []
        assert check_app_ui2_source(f"from src.services import {SVC_NAME}\n") != []
        assert check_app_ui2_source(f"import os\nx = os.environ.get('{ENV_NAME}')\n") != []

    def test_the_old_entry_check_cannot_be_satisfied_by_a_substring_trick(self):
        """舊名檢查以字界比對：新入口名（含舊名前綴）本身不被誤判成舊入口；字串中的獨立舊名則必紅。"""
        assert check_app_ui2_source(GOOD_APP_UI2 + f"\nS2 = 'see {FN_NAME}'\n") != []            # 新名出現在字串＝既有規則違規（非舊名誤判）
        assert not any(m == "string_constant_names_the_old_entry" for _k, m in check_app_ui2_source(GOOD_APP_UI2 + f"\nS2 = 'see {FN_NAME}'\n"))
        assert any(m == "string_constant_names_the_old_entry" for _k, m in check_app_ui2_source(GOOD_APP_UI2 + f"\nS3 = 'x {OLD_FN_NAME} y'\n"))


def test_module_import_is_side_effect_free_on_filesystem(monkeypatch):
    """重新載入模組不得做任何檔案系統操作（只有常數）。"""
    import importlib

    def boom(*a, **k):
        raise AssertionError("fs access at import")
    with monkeypatch.context() as m:
        for name in ("scandir", "listdir", "stat", "lstat"):
            m.setattr(os, name, boom)
        # 只重新執行本模組檔的頂層（不重載依賴，避免依賴自己讀檔）
        src = SVC_PATH.read_text(encoding="utf-8")
        code = compile(src, "<svc-copy>", "exec")
        ns = {"__name__": "svc_copy", "__file__": str(SVC_PATH)}
        exec(code, ns)                                              # noqa: S102 — 受測的是頂層無副作用
        assert callable(ns["run_local_lookup"])
    importlib.import_module("src.services.stock_local_lookup_service")


# ═══ 8. 研究證據旁路（R23.94 U1：同源同次、預設輸出不變、失敗去敏不阻查詢）═════════════════
import dataclasses as _dc
import inspect as _inspect

from shared.ui2_contract import stock_research_evidence as _EV


def _run_ev(world, request, *, environ=None, now=NOW, repo_root="__default__", cwd="__default__"):
    env = {ENV: str(world["data"])} if environ is None else environ
    return svc.run_local_lookup_with_evidence(
        request, environ=env, now=now,
        repo_root=world["repo"] if repo_root == "__default__" else repo_root,
        cwd=world["cwd"] if cwd == "__default__" else cwd)


def _items(ev):
    return {i.key: i for i in ev.items}


class TestResearchEvidenceSideChannel:
    def test_public_signatures_and_default_output_are_unchanged(self, world):
        assert list(_inspect.signature(svc.run_local_lookup).parameters) == ["request", "environ", "now", "repo_root", "cwd", "os_name"]
        assert (list(_inspect.signature(svc.run_local_lookup_with_evidence).parameters)
                == list(_inspect.signature(svc.run_local_lookup).parameters))
        _put(world)
        plain = _run(world, _query())
        resp, ev = _run_ev(world, _query())
        assert resp == plain and plain.ok is True and ev is not None                  # 回應逐位元相同；證據只是旁路
        assert "evidence" not in {f.name for f in _dc.fields(type(plain))} | {f.name for f in _dc.fields(type(plain.vm))}
        assert plain.vm.research_text == "🤖 研究解釋：尚未啟用 ⬜"                      # AI 解釋字樣不動，證據與它分離

    def test_default_path_never_builds_evidence(self, world, monkeypatch):
        _put(world)
        calls = []
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: calls.append(1))
        assert _run(world, _query()).ok is True
        assert calls == []                                                            # run_local_lookup 零證據呼叫

    def test_same_source_same_pass_facts_computed_once_and_shared(self, world, monkeypatch):
        _put(world)
        facts_seen, parse_calls, ev_args = [], [], []
        real_f, real_p, real_e = svc.build_stock_research_facts, svc.parse_local_ohlcv_csv, svc.build_stock_research_evidence

        def spy_f(*a, **k):
            f = real_f(*a, **k)
            facts_seen.append(f)
            return f

        def spy_p(data, *a, **k):
            if data:
                parse_calls.append(1)                                                 # 非空資料的解析（空 bytes 是代號探測）
            return real_p(data, *a, **k)

        def spy_e(*a, **k):
            ev_args.append((a, k))
            return real_e(*a, **k)

        monkeypatch.setattr(svc, "build_stock_research_facts", spy_f)
        monkeypatch.setattr(svc, "parse_local_ohlcv_csv", spy_p)
        monkeypatch.setattr(svc, "build_stock_research_evidence", spy_e)
        resp, ev = _run_ev(world, _query())
        assert resp.ok and ev is not None
        assert len(facts_seen) == 1 and parse_calls == [1] and len(ev_args) == 1      # facts 只算一次、只解析一次、證據只組一次
        (a, k), = ev_args
        assert a[0] is facts_seen[0]                                                   # 同一個 facts 物件（不重算、不手造）
        assert k["fetched_at"] is None and k["source_user_declared"] is True
        assert k["symbol"] == "0050" and k["staleness_days"] == 1                      # 資料日 6/30、台北今日 7/1
        assert "basis_verified" not in k and set(k) == {"symbol", "source_label", "staleness_days", "fetched_at", "source_user_declared"}

    def test_evidence_fields_come_from_the_same_pass(self, world):
        _put(world)
        resp, ev = _run_ev(world, _query())
        assert isinstance(ev, _EV.StockResearchEvidence)
        assert ev.symbol == "0050" and ev.as_of == END.isoformat() and ev.bar_count == 30
        assert END.isoformat() in resp.vm.as_of_text                                   # 卡片的資料日與證據的 as_of 來自同一次
        assert ev.fetched_at is None                                                   # 未知，不推定
        assert ev.source_user_declared is True and ev.price_basis_verified is False and ev.price_basis == "unadjusted_declared"
        assert resp.vm.source_text is not None and ev.source_label in resp.vm.source_text
        assert ev.freshness == _EV.FRESHNESS_FRESH and ev.staleness_days == 1
        assert _EV.LIMITATION_SESSION_ONLY in ev.limitations
        it = _items(ev)
        assert it["close"].value == 130.0 and it["ma_20"].value is not None           # 收盤 = 101+29；MA20 有值

    def test_evidence_values_equal_the_facts_values(self, world, monkeypatch):
        _put(world)
        seen = []
        real = svc.build_stock_research_facts
        monkeypatch.setattr(svc, "build_stock_research_facts", lambda *a, **k: (seen.append(real(*a, **k)), seen[-1])[1])
        _resp, ev = _run_ev(world, _query())
        f = seen[0]
        it = _items(ev)
        assert it["ma_20"].value == float(f.ma[20]) and it["bias20_pct"].value == float(f.bias20_pct)
        assert it["support_20d"].value == float(f.support_20d) and it["resistance_20d"].value == float(f.resistance_20d)
        assert it["volume_ratio5"].value == float(f.volume_ratio5)

    def test_missing_values_are_none_with_reason_not_zero(self, world):
        _put(world, data=_csv(n=5))
        resp, ev = _run_ev(world, _query())
        assert resp.ok and ev is not None
        it = _items(ev)
        for k in ("ma_240", "rsi14"):
            assert it[k].value is None and it[k].missing_reason == _EV.REASON_INSUFFICIENT_BARS, k
        assert not [i for i in ev.items if i.value == 0 and i.value is not None and i.key.startswith(("ma_", "rsi"))]
        assert all(i.value is None for i in ev.items if i.status == _EV.FieldState.MISSING)

    def test_stale_is_reported_as_stale_not_upgraded(self, world):
        _put(world, data=_csv(end=date(2026, 6, 1)))
        resp, ev = _run_ev(world, _query())
        assert resp.ok and ev.freshness == _EV.FRESHNESS_STALE and ev.staleness_days > STALE_DAYS_DAILY
        assert {i.status for i in ev.items if i.value is not None} == {_EV.FieldState.STALE}

    @pytest.mark.parametrize("days", [None, -3])
    def test_unknown_or_negative_staleness_is_undeterminable_never_fresh(self, world, monkeypatch, days):
        _put(world)
        monkeypatch.setattr(svc, "staleness_days", lambda *a, **k: days)
        resp, ev = _run_ev(world, _query())
        assert resp.ok is True and ev.freshness == _EV.FRESHNESS_UNDETERMINABLE and ev.staleness_days is None
        assert all(i.value is None for i in ev.items) and all(i.status in (_EV.FieldState.NOT_EVALUATED, _EV.FieldState.MISSING) for i in ev.items)
        assert resp == _run(world, _query())                                          # 原回應（含既有「視為過期」行為）完全不變

    def test_wrong_symbol_and_every_failure_leave_no_evidence_and_same_response(self, world):
        _put(world, data=_csv(symbol="2330"))
        resp, ev = _run_ev(world, _query(symbol="0050"))                              # 檔內是別的代號
        assert resp == _run(world, _query(symbol="0050")) and resp.ok is False and ev is None
        for req, env in ((_list(), None), (_query(symbol="ABC"), None), (_query(filename="nope.csv"), None),
                         (_query(), {})):                                              # list／壞代號／檔不存在／旗標關
            r, e = _run_ev(world, req, environ=env)
            assert e is None and r == _run(world, req, environ=env)

    def test_flag_off_or_non_local_paths_have_zero_caller(self, world, monkeypatch):
        _put(world)
        calls = []
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: calls.append(1))
        assert _run_ev(world, _query(), environ={})[1] is None
        assert _run_ev(world, _query(proof=_proof(bind="0.0.0.0")))[1] is None
        assert _run_ev(world, _query(proof=_proof(proxies=("x-forwarded-for",))))[1] is None
        assert _run_ev(world, _query(proof=_proof(present=False)))[1] is None
        assert calls == []                                                             # 隔離判定在前：非本機路徑連證據函式都不碰

    @pytest.mark.parametrize("exc", [ValueError("ZZSECRETMARKZZ https://x?token=abc"), TypeError("ZZSECRETMARKZZ")])
    def test_evidence_failure_is_desensitised_and_does_not_block_the_quote(self, world, monkeypatch, exc):
        _put(world)
        plain = _run(world, _query())
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(exc))
        resp, ev = _run_ev(world, _query())
        assert ev is None and resp == plain and resp.ok is True and resp.vm.has_data is True
        assert "ZZSECRETMARKZZ" not in repr(resp)

    def test_interrupts_from_the_evidence_builder_are_not_swallowed(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            _run_ev(world, _query())

    def test_no_stale_evidence_survives_into_the_next_call(self, world):
        _put(world)
        _r1, ev1 = _run_ev(world, _query())
        assert ev1 is not None
        _r2, ev2 = _run_ev(world, _query(symbol="2330"))                              # 檔內是 0050：這次必失敗
        assert ev2 is None
        _r3, ev3 = _run_ev(world, _query())
        assert ev3 == ev1 and ev3 is not ev1                                           # 每次重新組裝，不重用舊物件

    def test_nothing_is_persisted_or_cached(self, world):
        _put(world)
        before = sorted((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in world["data"].iterdir())
        tree_before = sorted(str(p) for p in world["tmp"].rglob("*"))
        env = {ENV: str(world["data"])}
        env_before = dict(env)
        _run_ev(world, _query(), environ=env)
        assert sorted((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in world["data"].iterdir()) == before
        assert sorted(str(p) for p in world["tmp"].rglob("*")) == tree_before
        assert env == env_before
        mutable = [n for n, v in vars(svc).items() if not n.startswith("__") and isinstance(v, (list, dict, set, bytearray))]
        assert mutable == []                                                           # 模組層無可變狀態（無快取／sink 殘留）

    def test_works_without_any_ai_configuration(self, world, monkeypatch):
        for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
            monkeypatch.delenv(k, raising=False)
        _put(world)
        resp, ev = _run_ev(world, _query())
        assert resp.ok and ev is not None and resp.vm.research_text == "🤖 研究解釋：尚未啟用 ⬜"

    def test_evidence_is_never_returned_for_a_non_ok_response(self, world, monkeypatch):
        _put(world)
        real = svc._assemble
        monkeypatch.setattr(svc, "_assemble", lambda data, sym, today, sink=None: (sink.append("STALE-EVIDENCE") if sink is not None else None,
                                                                                 svc._fail(OP_QUERY, REASON_PARSE_FAILED))[1])
        resp, ev = _run_ev(world, _query())
        assert resp.ok is False and ev is None                                         # 失敗回應一律不帶證據（即使 sink 被塞了東西）
        assert real is not None

    def test_the_service_imports_only_the_approved_evidence_symbols(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        got = {n.module: {a.name for a in n.names} for n in ast.walk(tree)
               if isinstance(n, ast.ImportFrom) and n.module and "stock_research_evidence" in n.module}
        assert got == {"src.services.stock_research_evidence_adapter": {"build_stock_research_evidence",
                                                                        "build_stock_research_evidence_from_assembly"},   # R23.122：TWSE 路徑的來源綁定入口
                       "shared.ui2_contract.stock_research_evidence": {"StockResearchEvidence", "SOURCE_LABEL_USER_SUBMITTED_11549",
                                                                       "USER_SUBMITTED_11549_LIMITATIONS",   # R23.123：L0 新增的兩個封閉常數
                                                                       "SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT", "LIMITATION_FINMIND_VOLUME_UNIT"}}   # R23.136：FinMind 帳號取得的兩個封閉常數（唯一新增路徑）


# ═══ 9. 證據失敗範圍（R23.94 SF-1／SF-2：任何 Exception 只讓證據缺席；BaseException 照常傳播；不留舊證據）═══════
class _CustomEvError(Exception):
    pass


class _CustomInterrupt(KeyboardInterrupt):
    pass


class _CustomBase(BaseException):
    pass


_EV_SECRET = "ZZSECRETMARKZZ https://x.example/?token=abc /tmp/secret"
_EV_EXCS = [RuntimeError, KeyError, AttributeError, ZeroDivisionError, OverflowError, MemoryError, _CustomEvError, ValueError, TypeError,
            OSError, AssertionError]


class TestEvidenceFailureScope:
    @pytest.mark.parametrize("exc_type", _EV_EXCS, ids=[e.__name__ for e in _EV_EXCS])
    def test_any_exception_leaves_the_quote_intact_and_identical(self, world, monkeypatch, caplog, exc_type):
        _put(world)
        plain = _run(world, _query())
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(exc_type(_EV_SECRET)))
        with caplog.at_level(0):
            resp, ev = _run_ev(world, _query())
        assert ev is None and resp == plain and resp.ok is True and resp.vm.has_data is True       # 價量回應完整保留，逐位元同預設
        for bad in ("ZZSECRETMARKZZ", "http", "token", "/tmp"):
            assert bad not in repr(resp) and bad not in caplog.text, bad                             # 結果與 log 皆不含原文

    @pytest.mark.parametrize("exc", [KeyboardInterrupt(), SystemExit(2), _CustomInterrupt(), _CustomBase(_EV_SECRET), GeneratorExit()],
                             ids=["KeyboardInterrupt", "SystemExit", "CustomKeyboardInterrupt", "CustomBaseException", "GeneratorExit"])
    def test_base_exceptions_propagate_and_leave_no_residue(self, world, monkeypatch, exc):
        _put(world)
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(exc))
        with pytest.raises(type(exc)):
            _run_ev(world, _query())
        assert vars(svc.run_local_lookup_with_evidence) == {} and vars(svc.run_local_lookup) == {}   # 無函式屬性快取
        monkeypatch.undo()
        resp, ev = _run_ev(world, _query())                                                          # 之後的呼叫完全正常，且是新組裝的證據
        assert resp.ok and ev is not None

    def test_second_call_failure_never_shows_the_previous_evidence(self, world, monkeypatch):
        """自帶「先成功一次」前置（不依賴測試順序）：第一次成功有證據；第二次 adapter 擲例外但原查詢 ok → 證據必為 None，不是上次那一份。"""
        _put(world)
        resp1, ev1 = _run_ev(world, _query())
        assert resp1.ok and ev1 is not None
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(RuntimeError(_EV_SECRET)))
        resp2, ev2 = _run_ev(world, _query())
        assert resp2.ok is True and resp2 == resp1 and ev2 is None
        assert vars(svc.run_local_lookup_with_evidence) == {}
        monkeypatch.undo()
        resp3, ev3 = _run_ev(world, _query())
        assert ev3 == ev1 and ev3 is not ev1                                                         # 恢復後是重新組裝，不是舊物件

    def test_failure_on_a_different_symbol_file_also_leaves_no_old_evidence(self, world, monkeypatch):
        _put(world, name="a.csv")
        _put(world, name="b.csv", data=_csv(symbol="2330"))
        _r, ev_a = _run_ev(world, _query(filename="a.csv", symbol="0050"))
        assert ev_a is not None
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (_ for _ in ()).throw(KeyError("x")))
        r2, ev_b = _run_ev(world, _query(filename="b.csv", symbol="2330"))
        assert r2.ok and ev_b is None

    def test_the_evidence_except_clause_is_exception_not_base_and_not_narrow(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_assemble")
        handlers = [h for t in ast.walk(fn) if isinstance(t, ast.Try) for h in t.handlers
                    if any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == "build_stock_research_evidence"
                           for b in t.body for c in ast.walk(b))]
        assert len(handlers) == 1 and ast.unparse(handlers[0].type) == "Exception" and handlers[0].name is None   # 不取 `as e`：沒有任何路徑能碰原文


# ═══ 10. 薄入口 run_local_lookup_with_research_evidence（R23.95／R23.96；回傳既有 LocalLookupResponse）═════════
from shared.ui2_contract import local_lookup_result as _LR
from shared.ui2_contract.local_lookup_request import LocalLookupResponse as _LLR


def _run_thin(world, request, *, environ=None, now=NOW, repo_root="__default__", cwd="__default__"):
    env = {ENV: str(world["data"])} if environ is None else environ
    return svc.run_local_lookup_with_research_evidence(
        request, environ=env, now=now,
        repo_root=world["repo"] if repo_root == "__default__" else repo_root,
        cwd=world["cwd"] if cwd == "__default__" else cwd)


def _all_texts(obj) -> list[str]:
    """遞迴收集 VM（frozen dataclass／tuple）內所有 str，用來證明某些字樣在整個 VM 的任何可見處都不存在。"""
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, (tuple, list)):
        for x in obj:
            out += _all_texts(x)
    elif _dc.is_dataclass(obj) and not isinstance(obj, type):
        for f in _dc.fields(obj):
            out += _all_texts(getattr(obj, f.name))
    return out


def _boom(exc):
    def f(*a, **k):
        raise exc
    return f


class TestThinResearchEvidenceEntry:
    def test_signature_is_identical_and_return_type_is_the_existing_response(self, world):
        assert (list(_inspect.signature(svc.run_local_lookup_with_research_evidence).parameters)
                == list(_inspect.signature(svc.run_local_lookup).parameters))
        _put(world)
        assert type(_run_thin(world, _query())) is _LLR

    def test_no_evidence_branch_is_bit_identical_to_run_local_lookup(self, world):
        _put(world, name="a.csv")
        _put(world, name="b.csv", data=_csv(symbol="2330"))
        cases = [(_list(), None), (_query(symbol="2330"), None), (_query(symbol="ABC"), None), (_query(filename="nope.csv"), None),
                 (_query(), {}), (_query(proof=_proof(bind="0.0.0.0")), None), (_query(proof=_proof(present=False)), None),
                 (_query(proof=_proof(proxies=("x-forwarded-for",))), None)]
        for req, env in cases:
            assert _run_thin(world, req, environ=env) == _run(world, req, environ=env), req

    def test_no_evidence_branch_returns_the_original_response_object(self, world, monkeypatch):
        _put(world)
        seen = []
        real = svc.run_local_lookup_with_evidence

        def spy(*a, **k):
            r = real(*a, **k)
            seen.append(r)
            return r
        monkeypatch.setattr(svc, "run_local_lookup_with_evidence", spy)
        out = _run_thin(world, _query(symbol="2330"))                                   # 檔內是 0050 → 失敗，無證據
        assert out is seen[0][0] and seen[0][1] is None

    def test_success_attaches_evidence_and_keeps_prices_and_research_text(self, world):
        _put(world)
        plain, thin = _run(world, _query()), _run_thin(world, _query())
        assert thin.ok and thin.vm.research_evidence is not None and plain.vm.research_evidence is None
        assert (thin.op, thin.ok, thin.reason_code, thin.filenames) == (plain.op, plain.ok, plain.reason_code, plain.filenames)
        stripped = _dc.replace(thin.vm, indicators=plain.vm.indicators, notes=plain.vm.notes, research_evidence=None)
        assert stripped == plain.vm                                                      # 只有指標格（缺值原因）、口徑句與證據區不同；價量與其他欄位逐位元相同
        assert thin.vm.ohlcv == plain.vm.ohlcv and thin.vm.close_text == plain.vm.close_text
        assert thin.vm.research_text == "🤖 研究解釋：尚未啟用 ⬜" == plain.vm.research_text
        ev = thin.vm.research_evidence
        assert ev.title == _LR.TEXT_EVID_TITLE and ev.freshness_text == _LR.TEXT_EVID_FRESH
        assert ev.fetched_at_text == _LR.TEXT_FETCHED_AT_UNKNOWN                         # fetched_at=None → 未知
        assert ev.session_text == _LR.TEXT_EVID_SESSION_ONLY_UI

    def test_same_source_same_pass(self, world, monkeypatch):
        _put(world)
        facts, parses, evs, helpers = [], [], [], []
        rf, rp, re_, rh = svc.build_stock_research_facts, svc.parse_local_ohlcv_csv, svc.build_stock_research_evidence, svc.with_research_evidence
        monkeypatch.setattr(svc, "build_stock_research_facts", lambda *a, **k: (facts.append(1), rf(*a, **k))[1])
        monkeypatch.setattr(svc, "parse_local_ohlcv_csv", lambda d, *a, **k: (parses.append(1) if d else None, rp(d, *a, **k))[1])
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: (evs.append(1), re_(*a, **k))[1])
        monkeypatch.setattr(svc, "with_research_evidence", lambda *a, **k: (helpers.append(1), rh(*a, **k))[1])
        assert _run_thin(world, _query()).vm.research_evidence is not None
        assert (facts, parses, evs, helpers) == ([1], [1], [1], [1])                     # facts／解析／證據／呈現各只做一次

    def test_default_run_local_lookup_never_touches_the_evidence_path(self, world, monkeypatch):
        _put(world)
        calls = []
        monkeypatch.setattr(svc, "build_stock_research_evidence", lambda *a, **k: calls.append(1))
        monkeypatch.setattr(svc, "with_research_evidence", lambda *a, **k: calls.append(2))
        assert _run(world, _query()).ok and calls == []

    def test_has_data_false_never_calls_the_helper(self, world, monkeypatch):
        _put(world)
        bad = svc._fail(OP_QUERY, REASON_PARSE_FAILED, vm=svc._no_value_vm("0050", "src"))
        good_ev = _run_ev(world, _query())[1]
        monkeypatch.setattr(svc, "run_local_lookup_with_evidence", lambda *a, **k: (bad, good_ev))
        calls = []
        monkeypatch.setattr(svc, "with_research_evidence", lambda *a, **k: calls.append(1))
        assert _run_thin(world, _query()) is bad and calls == []                          # 無資料 → 不呼叫 helper、回原 response

    @pytest.mark.parametrize("exc", [_LR.LocalLookupEvidenceError("evidence_shape"), ValueError("ZZSECRETMARKZZ"), RuntimeError("ZZSECRETMARKZZ https://x?token=abc"),
                                     KeyError("ZZSECRETMARKZZ"), AttributeError("x"), ZeroDivisionError(), OverflowError(), MemoryError(), _CustomEvError("x")],
                             ids=lambda e: type(e).__name__)
    def test_helper_failure_returns_the_original_response_without_text(self, world, monkeypatch, exc):
        _put(world)
        plain = _run(world, _query())
        monkeypatch.setattr(svc, "with_research_evidence", _boom(exc))
        out = _run_thin(world, _query())
        assert out == plain and out.vm.research_evidence is None and out.ok is True
        assert "ZZSECRETMARKZZ" not in repr(out) and "token" not in repr(out)

    @pytest.mark.parametrize("exc_type", [RuntimeError, KeyError, ValueError, TypeError, OverflowError, MemoryError], ids=lambda e: e.__name__)
    def test_adapter_failure_returns_the_original_response_and_no_residue(self, world, monkeypatch, exc_type):
        _put(world)
        first = _run_thin(world, _query())                                              # 自帶前置：先成功一次（不依賴測試順序）
        assert first.vm.research_evidence is not None
        monkeypatch.setattr(svc, "build_stock_research_evidence", _boom(exc_type("ZZSECRETMARKZZ")))
        second = _run_thin(world, _query())
        assert second == _run(world, _query()) and second.vm.research_evidence is None   # 第二次不得顯示第一次的證據
        assert "ZZSECRETMARKZZ" not in repr(second)
        assert vars(svc.run_local_lookup_with_research_evidence) == {} and vars(svc.run_local_lookup_with_evidence) == {}
        monkeypatch.undo()
        third = _run_thin(world, _query())
        assert third == first and third.vm.research_evidence is not first.vm.research_evidence   # 恢復後重新組裝，不是舊物件

    @pytest.mark.parametrize("target", ["with_research_evidence", "build_stock_research_evidence"])
    @pytest.mark.parametrize("exc", [KeyboardInterrupt(), SystemExit(1), _CustomInterrupt(), _CustomBase("x")],
                             ids=lambda e: type(e).__name__)
    def test_base_exceptions_propagate_and_leave_no_residue(self, world, monkeypatch, target, exc):
        _put(world)
        monkeypatch.setattr(svc, target, _boom(exc))
        with pytest.raises(type(exc)):
            _run_thin(world, _query())
        assert vars(svc.run_local_lookup_with_research_evidence) == {}
        monkeypatch.undo()
        assert _run_thin(world, _query()).vm.research_evidence is not None

    def test_mismatched_evidence_fails_closed_to_the_original_response(self, world, monkeypatch):
        _put(world, name="a.csv")
        _put(world, name="b.csv", data=_csv(symbol="2330", end=date(2026, 6, 29)))
        resp_a = _run(world, _query(filename="a.csv", symbol="0050"))
        _r, ev_other_symbol = _run_ev(world, _query(filename="b.csv", symbol="2330"))
        assert ev_other_symbol is not None
        monkeypatch.setattr(svc, "run_local_lookup_with_evidence", lambda *a, **k: (resp_a, ev_other_symbol))   # 代號與資料日皆不符
        out = _run_thin(world, _query(filename="a.csv"))
        assert out is resp_a and out.vm.research_evidence is None

    @pytest.mark.parametrize("days", [None, -3])
    def test_undeterminable_freshness_never_claims_normal_or_known_stale_with_evidence(self, world, monkeypatch, days):
        _put(world)
        monkeypatch.setattr(svc, "staleness_days", lambda *a, **k: days)
        plain = _run(world, _query())
        thin = _run_thin(world, _query())
        assert plain.vm.research_evidence is None
        # 既有無證據輸出不變：days=None 視為過期（資料過期）；days<0 現行視為未過期（資料正常）——證據分支都不得沿用這兩種宣稱
        assert ("資料過期" if days is None else "資料正常") in _all_texts(plain.vm)
        assert thin.ok and thin.vm.research_evidence is not None
        texts = _all_texts(thin.vm)
        assert not [t for t in texts if "資料正常" in t or "過期" in t]                   # 證據分支：整個 VM 任何可見處都不得宣稱正常或已知過期
        assert thin.vm.chip_text == _LR.TEXT_EVID_UNDETERMINABLE and thin.vm.notice_text is None
        assert thin.vm.research_evidence.freshness_text == _LR.TEXT_EVID_UNDETERMINABLE
        assert thin.vm.close_text == plain.vm.close_text and thin.vm.ohlcv == plain.vm.ohlcv    # 價量保留
        assert thin.vm.research_text == plain.vm.research_text

    def test_known_stale_and_fresh_are_consistent_across_the_card(self, world):
        _put(world, data=_csv(end=date(2026, 6, 1)))
        stale = _run_thin(world, _query())
        assert stale.vm.research_evidence.freshness_text.startswith("⚠ 過期") and stale.vm.chip_text == "資料過期"
        _put(world, name="a.csv")                                                        # 覆蓋成新鮮資料
        fresh = _run_thin(world, _query())
        assert fresh.vm.research_evidence.freshness_text == _LR.TEXT_EVID_FRESH and fresh.vm.chip_text == "資料正常"

    def test_nothing_is_persisted_and_no_ai_is_needed(self, world, monkeypatch):
        for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
            monkeypatch.delenv(k, raising=False)
        _put(world)
        before = sorted((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in world["data"].iterdir())
        tree_before = sorted(str(p) for p in world["tmp"].rglob("*"))
        env = {ENV: str(world["data"])}
        env_before = dict(env)
        out = _run_thin(world, _query(), environ=env)
        assert out.ok and out.vm.research_evidence is not None
        assert sorted((p.name, p.stat().st_mtime_ns, p.stat().st_size) for p in world["data"].iterdir()) == before
        assert sorted(str(p) for p in world["tmp"].rglob("*")) == tree_before and env == env_before
        assert [n for n, v in vars(svc).items() if not n.startswith("__") and isinstance(v, (list, dict, set, bytearray))] == []

    def test_the_thin_entry_is_a_single_composition_with_the_approved_imports(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "run_local_lookup_with_research_evidence")
        called = [c.func.id for c in ast.walk(fn) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)]
        assert called.count("run_local_lookup_with_evidence") == 1 and called.count("with_research_evidence") == 1
        assert not {"run_local_lookup", "_assemble", "_run_local_lookup", "build_stock_research_facts", "parse_local_ohlcv_csv"} & set(called)
        got = {n.module: {a.name for a in n.names} for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "shared.ui2_contract.local_lookup_result"}
        assert got == {"shared.ui2_contract.local_lookup_result": {"build_local_lookup_result", "with_research_evidence",
                                                                   "TEXT_LIMIT_UNADJUSTED",
                                                                   "format_taipei_fetched_at_text"}}      # R23.125 黃①：僅為 `_assemble_twse` 精確換掉該口徑句；R23.137 F7：僅為 `_assemble_finmind` 的抓取時間列（精確相等釘住，不是放寬）
        handlers = [h for h in ast.walk(fn) if isinstance(h, ast.ExceptHandler)]
        assert len(handlers) == 1 and ast.unparse(handlers[0].type) == "Exception" and handlers[0].name is None


# ═══ 11. R23.122／R23.123 方案 B：使用者提交的 11549 單日表 —— L3 精確 11 欄表頭分流 ═══════════════════════════════════
# ⚠️ 本節所有資料皆為「合成、非真資料」：代號可借用 2330／0050／00625K 的形狀，但價量全是自創數字，**不得**抄自任何真實 11549 檔。
import csv as _stdcsv
import io as _io

from shared.ui2_contract import stock_research_evidence as _E0
from src.compute.strategy.stock_research_facts import LIMITATION_BASIS_UNVERIFIED
from src.data.stock.stock_local_ohlcv import SOURCE_LOCAL_IMPORT, parse_local_ohlcv_csv

#: 與 `svc.TWSE_11549_HEADER` **獨立**的字面值（改壞 svc 的常數時此處不跟著變 → 測試轉紅）。
_TW_HEADER = ("日期", "證券代號", "證券名稱", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數")
_TW_OLD_TWSE_LABEL = "證交所（TWSE）上市個股日成交資訊｜資料集 11549｜OGDL 第1版"           # 解析器既有來源常數（保留不動；本分支不再使用它當顯示來源）
#: R23.123 總管逐字核准的來源欄值（獨立字面值；UI 另加「來源」前綴）與兩個固定限制句。
_TW_SOURCE = "使用者提交檔｜證交所上市個股日成交資訊（資料集 11549）｜授權 OGDL 第1版｜官方下載路徑未驗證"
_TW_LIM_SINGLE = "僅單日一根，均線等指標需更多日資料，未補 0。"
_TW_LIM_VOLUME = "量為檔內「成交股數」欄原值，單位未經系統驗證。"
_TW_NAME_MARK = "ZZ合成名稱ZZ"                       # 證券名稱欄的哨兵：不得出現在任何輸出
_TW_DATE_ROC = "1150630"                              # 民國 115 年 6 月 30 日＝2026-06-30（合成日期，非真實資料日）
_TW_D = date(2026, 6, 30)


def _tw_row(code="2330", *, d=_TW_DATE_ROC, name=_TW_NAME_MARK, shares="4321", amount="ZZ-NOT-READ", o="11.10", h="12.30",
            low="10.90", c="11.70", chg="0.20", n="12") -> list[str]:
    """合成列：價量為自創數字（非真行情）；成交金額預設為一個非數字哨兵（證明本層不讀金額欄）。"""
    return [d, code, name, shares, amount, o, h, low, c, chg, n]


def _tw_csv(rows, *, header=_TW_HEADER, eol="\r\n", quote_all=True, bom=False) -> bytes:
    buf = _io.StringIO()
    w = _stdcsv.writer(buf, quoting=_stdcsv.QUOTE_ALL if quote_all else _stdcsv.QUOTE_MINIMAL, lineterminator=eol)
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return (b"\xef\xbb\xbf" if bom else b"") + buf.getvalue().encode("utf-8")


def _tw_world(world, rows=None, **kw):
    _put(world, data=_tw_csv([_tw_row()] if rows is None else rows, **kw))


def _now_after(days: int) -> datetime:
    return datetime(2026, 7, 1, 2, 0, tzinfo=timezone.utc) + timedelta(days=days - 1)       # days=1 → NOW（台北 2026-07-01）；資料日 6/30 起算


def _is_parse_failed_missing(r) -> bool:
    return (r.ok is False and r.reason_code == REASON_PARSE_FAILED and r.vm is not None and r.vm.has_data is False
            and r.vm.state is QuoteViewState.MISSING and r.vm.close_text is None and r.vm.ohlcv == () and r.vm.indicators == ()
            and r.vm.research_evidence is None)


class TestTwse11549HeaderDispatch:
    # ── 契約釘死 ──
    def test_header_constant_is_exactly_the_eleven_names_in_order(self):
        assert svc.TWSE_11549_HEADER == _TW_HEADER and len(set(_TW_HEADER)) == 11

    def test_l0_constants_the_l3_depends_on_are_the_approved_verbatim_strings(self):
        assert _E0.SOURCE_LABEL_USER_SUBMITTED_11549 == _TW_SOURCE and len(_TW_SOURCE) == 52 <= 64
        assert _E0.USER_SUBMITTED_11549_LIMITATIONS == (_TW_LIM_SINGLE, _TW_LIM_VOLUME)
        assert svc.SOURCE_LABEL_USER_SUBMITTED_11549 is _E0.SOURCE_LABEL_USER_SUBMITTED_11549
        assert not hasattr(svc, "SOURCE_PREFIX_CUSTOMER_11549")                                   # 上一版的「客戶提交之 11549 檔」前綴已取消

    # ── 成功：單日一根、缺值不補 0、來源顯名 ──
    def test_exact_header_succeeds_as_single_day_with_honest_source_and_missing_indicators(self, world):
        _tw_world(world)
        r = _run(world, _query(symbol="2330"))
        assert r.ok is True and r.reason_code is None and r.op == OP_QUERY
        vm = r.vm
        assert vm.has_data and vm.state is QuoteViewState.OK and vm.symbol == "2330"
        assert vm.close_text == "11.70" and vm.as_of_text == "資料日 2026-06-30"
        assert [(c.key, c.value_text, c.is_missing) for c in vm.ohlcv] == [
            ("open", "11.10", False), ("high", "12.30", False), ("low", "10.90", False), ("close", "11.70", False),
            ("volume", "4,321", False)]
        # 單日一根：MA／乖離／量比／支撐壓力全部如實缺值（不補 0、不複製成假歷史）
        assert all(c.is_missing and c.value_text == TEXT_MISSING for c in vm.indicators)
        assert vm.fetched_at_text == "抓取時間未知"                                        # fetched_at=None；不讀 mtime、不以資料日代替
        assert vm.source_text == f"來源 {_TW_SOURCE}"                                      # 逐字；使用者提交是取得方式，不附「使用者自述，未經系統驗證」
        assert "使用者自述" not in vm.source_text and "官方直抓" not in vm.source_text and "已驗證" not in vm.source_text and "即時" not in vm.source_text
        # R23.125 黃①：L0 內建的「由使用者聲明」口徑句在本分支被換成既有未驗字樣（使用者提交≠口徑聲明）；順序與其他 notes 不變
        assert vm.notes == (LIMITATION_BASIS_UNVERIFIED, "日K非即時")

    def test_name_amount_columns_are_never_read_or_echoed(self, world):
        _tw_world(world, [_tw_row(amount="", name=_TW_NAME_MARK), _tw_row("0050", amount="1,234,567")])   # 金額空白／帶千分位都不影響（欄位不使用）
        for sym in ("2330", "0050"):
            r = _run_thin(world, _query(symbol=sym))
            assert r.ok is True
            assert _TW_NAME_MARK not in "".join(_all_texts(r.vm)) and "ZZ-NOT-READ" not in "".join(_all_texts(r.vm))

    @pytest.mark.parametrize("code", ["0050", "00625K", "2330", "6488"])
    def test_symbols_keep_leading_zero_and_alpha_suffix(self, world, code):
        _tw_world(world, [_tw_row("9999", c="9.90", h="9.95", low="9.80", o="9.85"), _tw_row(code)])
        r = _run(world, _query(symbol=code))
        assert r.ok is True and r.vm.symbol == code and r.vm.close_text == "11.70"

    @pytest.mark.parametrize("raw,iso", [("1150630", "2026-06-30"), ("20260630", "2026-06-30"), ("2026-06-30", "2026-06-30")])
    def test_roc_and_other_accepted_date_shapes(self, world, raw, iso):
        _tw_world(world, [_tw_row(d=raw)])
        r = _run(world, _query(symbol="2330"))
        assert r.ok is True and r.vm.as_of_text == f"資料日 {iso}"

    @pytest.mark.parametrize("kw", [dict(eol="\n"), dict(eol="\r"), dict(quote_all=False), dict(bom=True), dict(eol="\n", quote_all=False, bom=True)])
    def test_line_ending_quoting_and_one_bom_variants_still_dispatch_to_twse(self, world, kw):
        _tw_world(world, **kw)
        r = _run(world, _query(symbol="2330"))
        assert r.ok is True and r.vm.close_text == "11.70", kw

    def test_other_rows_content_does_not_affect_the_target_row(self, world):
        other_bad = _tw_row("1101", d="", o="", h="", low="", c="", shares="")                          # 其他代號：全空、日期空
        other_date = _tw_row("1102", d="1150601")                                                      # 其他代號：不同日期
        _tw_world(world, [other_bad, other_date, _tw_row("2330")])
        r = _run(world, _query(symbol="2330"))
        assert r.ok is True and r.vm.as_of_text == "資料日 2026-06-30"

    # ── 新鮮度 ──
    @pytest.mark.parametrize("age_days,stale", [(0, False), (1, False), (STALE_DAYS_DAILY, False), (STALE_DAYS_DAILY + 1, True), (15, True)])
    def test_staleness_follows_the_shared_rule(self, world, age_days, stale):
        _tw_world(world)
        now = datetime(2026, 6, 30, 2, 0, tzinfo=timezone.utc) + timedelta(days=age_days)           # 台北 6/30 + age_days
        r = _run(world, _query(symbol="2330"), now=now)
        assert r.ok is True
        assert (r.vm.state is QuoteViewState.STALE) is stale and (r.vm.chip_text == "資料過期") is stale
        assert r.vm.close_text == "11.70"                                                             # 過期仍顯示最後收盤

    def test_today_earlier_than_the_data_date_fails_loud(self, world):
        _tw_world(world)
        r = _run(world, _query(symbol="2330"), now=datetime(2026, 6, 29, 2, 0, tzinfo=timezone.utc))   # 台北 6/29 < 資料日 6/30
        assert _is_parse_failed_missing(r)

    # ── 缺值 fail-closed（13 缺價情境）──
    @pytest.mark.parametrize("shares", ["", "4321"], ids=["no_price_and_no_volume", "no_price_but_volume_present"])
    def test_four_empty_prices_fail_closed_never_zero_and_never_halted(self, world, shares):
        _tw_world(world, [_tw_row("2321", o="", h="", low="", c="", shares=shares, chg="", n="0")])
        for fn in (_run, _run_thin):
            r = fn(world, _query(symbol="2321"))
            assert _is_parse_failed_missing(r)
            text = "".join(_all_texts(r.vm))
            assert "停牌" not in text and "0.00" not in text and "0" not in r.vm.notice_text.replace("非 0", "")

    @pytest.mark.parametrize("col", ["o", "h", "low", "c"])
    def test_a_single_missing_price_fails_closed(self, world, col):
        _tw_world(world, [_tw_row(**{col: "--"})])
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))

    def test_missing_volume_and_missing_date_fail_closed(self, world):
        _tw_world(world, [_tw_row(shares="")])
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))
        _tw_world(world, [_tw_row(d="")])
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))

    def test_real_zero_volume_is_valid_and_distinct_from_missing(self, world):
        _tw_world(world, [_tw_row(shares="0")])
        r = _run(world, _query(symbol="2330"))
        assert r.ok is True and r.vm.ohlcv[-1].value_text == "0" and r.vm.ohlcv[-1].is_missing is False

    # ── 未知／重複／錯代號 ──
    def test_unknown_code_keeps_the_existing_parse_failed_missing_semantics(self, world):
        _tw_world(world)
        r = _run(world, _query(symbol="9999"))
        assert _is_parse_failed_missing(r) and r.vm.symbol == "9999" and r.vm.notice_text == "資料未備（非 0）"
        assert "查無" not in "".join(_all_texts(r.vm))
        # 與舊英文契約「檔內沒有該代號」同一個固定碼與同一個 VM 形狀
        _put(world, name="b.csv", data=_csv(symbol="0050"))
        legacy = _run(world, _query(filename="b.csv", symbol="9999"))
        assert (legacy.ok, legacy.reason_code) == (r.ok, r.reason_code) and legacy.vm == r.vm

    def test_duplicate_target_rows_fail_loud(self, world):
        _tw_world(world, [_tw_row(), _tw_row()])
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))

    def test_invalid_symbol_is_bad_request_before_any_file_is_read(self, world):
        _tw_world(world)
        r = _run(world, _query(symbol="ABC"))
        assert (r.ok, r.reason_code) == (False, REASON_BAD_REQUEST)

    def test_non_utf8_body_with_exact_header_fails_loud(self, world):
        good = _tw_csv([_tw_row()])
        _put(world, data=good + b"\xff\xfe\x80")
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))

    # ── 近似／混合／畸形表頭：fail loud（不猜格式）──
    @staticmethod
    def _variants():
        h = list(_TW_HEADER)
        row = _tw_row()
        swapped = h[:]
        swapped[0], swapped[1] = swapped[1], swapped[0]
        swapped_row = row[:]
        swapped_row[0], swapped_row[1] = swapped_row[1], swapped_row[0]
        en = ["stock_id", "date", "open", "high", "low", "close", "volume"]
        return {
            "missing_last_column": (h[:-1], row[:-1]),
            "missing_a_required_column": (h[:3] + h[4:], row[:3] + row[4:]),
            "extra_trailing_column": (h + ["備註"], row + ["x"]),
            "extra_trailing_empty_column": (h + [""], row + [""]),
            "extra_leading_column": (["序"] + h, ["1"] + row),
            "two_columns_swapped": (swapped, swapped_row),
            "reversed_order": (h[::-1], row[::-1]),
            "english_plus_chinese_mixed": (en + ["證券名稱"], ["2330", "2026-06-30", "11.1", "12.3", "10.9", "11.7", "4321", _TW_NAME_MARK]),
            "chinese_plus_english_mixed": (h + en, row + ["2330", "2026-06-30", "11.1", "12.3", "10.9", "11.7", "4321"]),
            "fullwidth_space_padded_name": (["日期　"] + h[1:], row),
            "ascii_space_padded_name": ([" 日期"] + h[1:], row),
            "one_name_in_a_variant_glyph": (["日期"] + ["証券代號"] + h[2:], row),
            "duplicate_column": (h[:-1] + ["日期"], row),
            "english_openapi_json_keys": (["Date", "Code", "Name", "TradeVolume", "TradeValue", "OpeningPrice", "HighestPrice",
                                           "LowestPrice", "ClosingPrice", "Change", "Transaction"], row),
        }

    @pytest.mark.parametrize("label", list(_variants.__func__().keys()))
    def test_near_mixed_or_malformed_headers_fail_loud_and_do_not_leak(self, world, label):
        header, row = self._variants()[label]
        _put(world, data=_tw_csv([row], header=header))
        for fn in (_run, _run_thin):
            r = fn(world, _query(symbol="2330"))
            assert _is_parse_failed_missing(r), label
            assert _TW_NAME_MARK not in "".join(_all_texts(r.vm)) and "11.70" not in "".join(_all_texts(r.vm))

    def test_english_plus_chinese_mixed_header_would_have_been_accepted_by_the_legacy_parser(self):
        """證明 REJECT 這一支是必要的：沒有它，英文＋中文混合表頭會被舊解析器照單全收（額外欄被忽略）。"""
        header, row = self._variants()["english_plus_chinese_mixed"]
        data = _tw_csv([row], header=header)
        assert parse_local_ohlcv_csv(data, "2330", today=TODAY_TPE).state == "ok"
        assert svc._header_kind(data) == "reject"

    def test_double_bom_is_rejected_but_a_single_bom_is_accepted(self, world):
        _put(world, data=b"\xef\xbb\xbf" + _tw_csv([_tw_row()], bom=True))
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))
        _put(world, data=_tw_csv([_tw_row()], bom=True))
        assert _run(world, _query(symbol="2330")).ok is True

    @pytest.mark.parametrize("data,kind", [
        (b"", "legacy"), (b"\n", "legacy"), (b"\xef\xbb\xbf", "legacy"), (b"\xff\xfe", "legacy"), (b"\x00" * 8, "legacy"),
        ("日期,證券代號\n".encode(), "reject"), ("日期".encode(), "reject"), ("日期,證券代號,證券名稱,成交股數,成交金額,開盤價,最高價,最低價,收盤價,漲跌價差,成交筆數".encode(), "twse"),
        (b'"unterminated,header\n', "legacy"), (b"stock_id,date,open,high,low,close,volume\n", "legacy"),
        (b"stock_id,date,open,max,min,close,Trading_Volume\n", "legacy"), ("備註,stock_id,date,open,high,low,close,volume\n".encode(), "legacy"),
        ("stock_id,date,open,high,low,close,volume,成交股數\n".encode(), "reject"),
        (_tw_csv([]), "twse"), (_tw_csv([_tw_row()], eol="\r"), "twse"),
        (_tw_csv([_tw_row()], bom=True), "twse"),                                                 # 一個 BOM：與兩個解析器的編碼契約一致，接受
        (b"\xef\xbb\xbf" + _tw_csv([_tw_row()], bom=True), "reject"),                           # 兩個 BOM：第二個留在第一欄 → 不吻合 → fail loud（不靠解析器的後備攔截）
    ])
    def test_header_kind_never_raises_and_classifies(self, data, kind):
        assert svc._header_kind(data) == kind

    # ── R23.125 黃④：首行空白＋混合表頭（英文欄名＋中文欄名）不得漏過 REJECT（舊解析器會略過空白行、把第二行當表頭而放行）──
    _MIXED = "stock_id,date,open,high,low,close,volume,成交股數"
    _LEG_ROW = "0050,2026-06-30,10.0,12.0,9.0,11.0,1000"

    @pytest.mark.parametrize("prefix", [b"\n", b"\r\n", b"\r", b"\n\n\r\n", b"\xef\xbb\xbf\n", b"\xef\xbb\xbf\r\n\r\n"])
    def test_blank_leading_lines_before_a_mixed_header_are_rejected_fail_loud(self, world, prefix):
        mixed = prefix + (self._MIXED + "\n0050,2026-06-30,10.0,12.0,9.0,11.0,1000,5\n").encode()
        assert svc._header_kind(mixed) == "reject"
        _put(world, data=mixed)
        for fn in (_run, _run_thin):
            r = fn(world, _query(symbol="0050"))
            assert _is_parse_failed_missing(r), (prefix, fn.__name__)
        r, ev = _run_ev(world, _query(symbol="0050"))
        assert ev is None and _is_parse_failed_missing(r)
        # 與「無空白行」的同一份表頭結果一致（同為 fail loud，不因前面多一行空白而放行）
        _put(world, data=(self._MIXED + "\n0050,2026-06-30,10.0,12.0,9.0,11.0,1000,5\n").encode())
        assert _is_parse_failed_missing(_run(world, _query(symbol="0050")))

    @pytest.mark.parametrize("hdr", [
        "stock_id,date,open,high,low,close,volume,證券名稱", "成交股數,stock_id,date,open,high,low,close,volume",
        "stock_id,date,open,max,min,close,Trading_Volume,收盤價", " 日期 ,stock_id,date,open,high,low,close,volume"])
    def test_blank_leading_lines_before_other_mixed_or_near_headers_are_rejected(self, hdr):
        assert svc._header_kind(b"\n" + hdr.encode() + b"\n") == "reject"
        assert svc._header_kind(hdr.encode() + b"\n") == "reject"                                # 無空白行時本來就拒（一致）

    def test_blank_leading_lines_before_the_exact_chinese_header_never_pass_as_twse(self, world):
        data = b"\n" + _tw_csv([_tw_row()])                                                       # 契約是「第一行」精確吻合；前面有空白行不是精確契約
        assert svc._header_kind(data) != "twse"
        _put(world, data=data)
        assert _is_parse_failed_missing(_run(world, _query(symbol="2330")))

    @pytest.mark.parametrize("prefix", [b"", b"\n", b"\r\n", b"\xef\xbb\xbf", b"\xef\xbb\xbf\n", b"\n\n"])
    def test_legacy_english_csv_still_works_with_bom_or_blank_leading_lines(self, world, prefix):    # 正控：合法舊格式回歸（含 BOM、空白行）
        data = prefix + b"stock_id,date,open,high,low,close,volume\n" + self._LEG_ROW.encode() + b"\n"
        assert svc._header_kind(data) == "legacy"
        _put(world, data=data)
        r = _run(world, _query(symbol="0050"))
        assert r.ok is True and r.vm.close_text == "11.00" and r.vm.source_text == f"來源 {SOURCE_LOCAL_IMPORT}｜使用者自述，未經系統驗證"

    @pytest.mark.parametrize("data", [b"", b"\n", b"\n\n", b"\xef\xbb\xbf\n\r\n", b"  \n", b"\n  \nstock_id,date\n"])
    def test_blank_only_or_whitespace_files_stay_legacy_and_never_raise(self, data):
        assert svc._header_kind(data) == "legacy"

    # ── 舊英文歷史 CSV：行為不變 ──
    def test_legacy_english_csv_is_unchanged_and_never_touches_the_twse_parser(self, world, monkeypatch):
        _put(world)
        monkeypatch.setattr(svc, "parse_twse_daily_ohlcv_csv", _boom(AssertionError("legacy path must not call the TWSE parser")))
        monkeypatch.setattr(svc, "assemble_twse_source_facts", _boom(AssertionError("legacy path must not call the TWSE assembler")))
        monkeypatch.setattr(svc, "build_stock_research_evidence_from_assembly", _boom(AssertionError("no assembly evidence on legacy")))
        r = _run(world, _query())
        assert r.ok and r.vm.source_text == f"來源 {SOURCE_LOCAL_IMPORT}｜使用者自述，未經系統驗證"
        assert r.vm.notes[0] == _LR.TEXT_LIMIT_UNADJUSTED                                         # 本機匯入仍寫「由使用者聲明」
        t = _run_thin(world, _query())
        assert t.vm.research_evidence is not None and "客戶提交" not in "".join(_all_texts(t.vm))
        resp, ev = _run_ev(world, _query())
        assert resp == r and ev.source_label == SOURCE_LOCAL_IMPORT and ev.source_user_declared is True

    def test_twse_path_never_calls_the_legacy_file_parser_on_the_file(self, world, monkeypatch):
        _tw_world(world)
        seen = []
        real = svc.parse_local_ohlcv_csv
        monkeypatch.setattr(svc, "parse_local_ohlcv_csv", lambda d, *a, **k: (seen.append(bool(d)), real(d, *a, **k))[1])
        assert _run(world, _query(symbol="2330")).ok is True
        assert not any(seen)                                                                        # 只剩上游「空 bytes 探代號」那一次

    # ── 三個入口一致、證據 ──
    def test_three_entries_agree_and_thin_attaches_evidence(self, world):
        _tw_world(world)
        plain = _run(world, _query(symbol="2330"))
        resp, ev = _run_ev(world, _query(symbol="2330"))
        thin = _run_thin(world, _query(symbol="2330"))
        assert resp == plain and ev is not None and plain.vm.research_evidence is None
        assert thin.ok and thin.vm.research_evidence is not None
        assert _dc.replace(thin.vm, notes=plain.vm.notes, research_evidence=None) == plain.vm       # 價量／來源／指標格與 plain 逐位元相同；只差口徑句與證據區
        assert (thin.op, thin.ok, thin.reason_code, thin.filenames) == (plain.op, plain.ok, plain.reason_code, plain.filenames)
        assert thin.vm.research_text == plain.vm.research_text == "🤖 研究解釋：尚未啟用 ⬜"

    def test_evidence_values_pin_source_user_declared_and_basis(self, world):
        _tw_world(world)
        resp, ev = _run_ev(world, _query(symbol="2330"))
        assert ev.source_label == _TW_SOURCE != _TW_OLD_TWSE_LABEL    # 證據來源＝使用者提交檔（不是舊 TWSE 常數）
        assert ev.source_user_declared is False                       # 與 VM 層一致（使用者提交＝取得方式，不是口徑聲明）
        assert _TW_LIM_SINGLE in ev.limitations and _TW_LIM_VOLUME in ev.limitations and ev.limitations.count(_E0.LIMITATION_SESSION_ONLY) == 1
        assert _E0.LIMITATION_BASIS_UNVERIFIED in ev.limitations and not any(w in x for x in ev.limitations for w in ("聲明", "使用者"))
        assert ev.price_basis_verified is False and ev.price_basis == "unverified"
        assert ev.fetched_at is None and ev.bar_count == 1 and ev.is_session_only is True
        items = _items(ev)
        for k in ("ma_5", "ma_20", "ma_60", "ma_120", "ma_240", "rsi14", "volume_ratio5", "bias20_pct", "support_20d", "resistance_20d"):
            assert items[k].value is None and items[k].missing_reason == "insufficient_bars", k
        assert items["close"].value == pytest.approx(11.70)

    def test_thin_entry_vm_and_evidence_layers_agree_and_carry_the_two_fixed_limitations(self, world):
        _tw_world(world)
        thin = _run_thin(world, _query(symbol="2330"))
        sec = thin.vm.research_evidence
        assert thin.vm.source_text == sec.source_text == f"來源 {_TW_SOURCE}"             # 兩層來源逐字一致，且都沒有「使用者自述」
        assert "使用者自述" not in "".join(_all_texts(thin.vm))
        assert "由使用者聲明" not in "".join(_all_texts(thin.vm))                          # L0 內建的聲明句在有證據時被移除
        shown = thin.vm.notes + sec.limitations
        assert _TW_LIM_SINGLE in shown and _TW_LIM_VOLUME in shown                        # 兩個固定限制句逐字出現在畫面可見處
        assert LIMITATION_BASIS_UNVERIFIED in shown and "日K非即時" in shown
        assert sec.fetched_at_text == "抓取時間未知" and sec.freshness_text == _LR.TEXT_EVID_FRESH
        assert any("下列指標根數不足而無法計算：" in x for x in sec.limitations)
        stale = _run_thin(world, _query(symbol="2330"), now=_now_after(16))
        assert stale.vm.research_evidence.freshness_text.startswith("⚠ 過期") and stale.vm.chip_text == "資料過期"

    def test_source_fits_the_existing_quote_limit_without_truncation(self, world):
        from shared.ui2_contract.quote_view import SOURCE_MAX_LEN
        assert SOURCE_MAX_LEN == 64 and len(_TW_SOURCE) <= SOURCE_MAX_LEN                  # 不改上限、不截斷
        _tw_world(world)
        assert _run(world, _query(symbol="2330")).vm.source_text.removeprefix("來源 ") == _TW_SOURCE

    def test_limitations_only_exist_in_the_user_submitted_evidence(self, world):
        _tw_world(world)
        _put(world, name="b.csv", data=_csv())
        _, ev_legacy = _run_ev(world, _query(filename="b.csv"))
        assert not {_TW_LIM_SINGLE, _TW_LIM_VOLUME} & set(ev_legacy.limitations)

    # ── R23.125 黃①：所有 11549 VM（成功／證據失敗回退）都不得殘留「由使用者聲明」口徑句；舊英文歷史路徑不變 ──
    def test_no_user_declared_basis_sentence_on_any_11549_entry_or_fallback(self, world, monkeypatch):
        _tw_world(world)
        plain = _run(world, _query(symbol="2330"))
        resp, ev = _run_ev(world, _query(symbol="2330"))
        thin = _run_thin(world, _query(symbol="2330"))
        assert ev is not None and thin.vm.research_evidence is not None
        for name, vm in (("plain", plain.vm), ("with_evidence", resp.vm), ("thin", thin.vm)):
            text = "".join(_all_texts(vm))
            assert _LR.TEXT_LIMIT_UNADJUSTED not in text and "由使用者聲明" not in text and "使用者聲明" not in text, name
            assert LIMITATION_BASIS_UNVERIFIED in vm.notes + (vm.research_evidence.limitations if vm.research_evidence else ()), name
        monkeypatch.setattr(svc, "build_stock_research_evidence_from_assembly", _boom(RuntimeError(_EV_SECRET)))   # 薄入口證據組裝失敗回退
        for name, fb in (("thin_fallback", _run_thin(world, _query(symbol="2330"))), ("with_evidence_fallback", _run_ev(world, _query(symbol="2330"))[0])):
            assert fb.ok and fb.vm.research_evidence is None, name
            text = "".join(_all_texts(fb.vm))
            assert "使用者聲明" not in text and LIMITATION_BASIS_UNVERIFIED in fb.vm.notes, name

    def test_only_the_unadjusted_declared_sentence_is_swapped_other_notes_untouched(self, world):
        _tw_world(world)
        vm = _run(world, _query(symbol="2330")).vm
        assert vm.notes == (LIMITATION_BASIS_UNVERIFIED, "日K非即時") and _LR.TEXT_LIMIT_NOT_REALTIME in vm.notes
        assert vm.source_text == f"來源 {_TW_SOURCE}" and "使用者自述" not in vm.source_text          # 來源列不受影響

    def test_legacy_english_path_keeps_the_declared_sentence_positive_control(self, world):
        _put(world)
        for vm in (_run(world, _query()).vm, _run_ev(world, _query())[0].vm):
            assert vm.notes[0] == _LR.TEXT_LIMIT_UNADJUSTED and "由使用者聲明" in "".join(_all_texts(vm))      # 英文歷史路徑一個字不變
        thin = _run_thin(world, _query())                                                          # 薄入口有證據時由 L0 helper 換成證據口徑句（既有行為）
        assert thin.ok and thin.vm.research_evidence is not None

    # ── R23.125 黃②：成交金額欄「純數字」也不得被讀／影響任何輸出（原 fixture 只有非數字哨兵／空白／千分位，讀金額欄的突變抓不到）──
    def test_numeric_amount_column_values_never_change_any_output(self, world):
        def snap(amount):
            _tw_world(world, [_tw_row(amount=amount), _tw_row("0050", amount=amount)])
            return [(sym, _run(world, _query(symbol=sym)), _run_ev(world, _query(symbol=sym)), _run_thin(world, _query(symbol=sym))) for sym in ("2330", "0050")]
        base = snap("5000")
        assert all(t[1].ok for t in base)
        for amount in ("0", "1", "-5", "99999999999999999999", "1e308", "4321", "11.70", "46,787.00", "NaN", "inf"):
            assert snap(amount) == base, amount

    # ── R23.125 黃③：service 單一入口防護——模組層 public 函式／類別只允許核准的三個入口（再加第二個 public 入口＝紅燈）──
    def test_service_module_public_surface_is_exactly_the_three_approved_entries(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        public = sorted(n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not n.name.startswith("_"))
        assert public == ["run_local_lookup", "run_local_lookup_with_evidence", "run_local_lookup_with_research_evidence"]

    def test_failures_never_carry_evidence_or_original_text(self, world):
        _tw_world(world, [_tw_row("2321", o="", h="", low="", c="", shares="4321")])
        r, ev = _run_ev(world, _query(symbol="2321"))
        assert ev is None and _is_parse_failed_missing(r)
        assert _TW_NAME_MARK not in "".join(_all_texts(r.vm))

    def test_same_pass_parse_and_assemble_once_and_evidence_from_the_same_assembly(self, world, monkeypatch):
        _tw_world(world)
        calls = {"parse": 0, "asm": 0, "ev": []}
        rp, ra, re_ = svc.parse_twse_daily_ohlcv_csv, svc.assemble_twse_source_facts, svc.build_stock_research_evidence_from_assembly
        asm_out = []
        monkeypatch.setattr(svc, "parse_twse_daily_ohlcv_csv", lambda *a, **k: (calls.__setitem__("parse", calls["parse"] + 1), rp(*a, **k))[1])
        monkeypatch.setattr(svc, "assemble_twse_source_facts", lambda *a, **k: (calls.__setitem__("asm", calls["asm"] + 1), asm_out.append(ra(*a, **k)), asm_out[-1])[2])
        monkeypatch.setattr(svc, "build_stock_research_evidence_from_assembly", lambda a, **k: (calls["ev"].append(a), re_(a, **k))[1])
        assert _run_thin(world, _query(symbol="2330")).vm.research_evidence is not None
        assert calls["parse"] == 1 and calls["asm"] == 1 and len(calls["ev"]) == 1 and calls["ev"][0].facts is asm_out[0].facts and calls["ev"][0].source == _TW_SOURCE

    def test_evidence_failure_only_removes_the_evidence(self, world, monkeypatch):
        _tw_world(world)
        plain = _run(world, _query(symbol="2330"))
        monkeypatch.setattr(svc, "build_stock_research_evidence_from_assembly", _boom(RuntimeError(_EV_SECRET)))
        resp, ev = _run_ev(world, _query(symbol="2330"))
        thin = _run_thin(world, _query(symbol="2330"))
        assert ev is None and resp == plain and thin == plain and thin.vm.research_evidence is None
        assert "ZZSECRETMARKZZ" not in "".join(_all_texts(thin.vm))

    def test_assembly_failure_maps_to_parse_failed_without_text(self, world, monkeypatch):
        _tw_world(world)
        for exc in (ValueError("ZZSECRETMARKZZ"), TypeError("ZZSECRETMARKZZ"), ArithmeticError("ZZSECRETMARKZZ")):
            monkeypatch.setattr(svc, "assemble_twse_source_facts", _boom(exc))
            r = _run(world, _query(symbol="2330"))
            assert _is_parse_failed_missing(r) and "ZZSECRETMARKZZ" not in _all_text(r)

    # ── 靜態守衛 ──
    def test_false_declared_literal_is_confined_to_the_11549_branch(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        found = []
        for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            for c in (x for x in ast.walk(fn) if isinstance(x, ast.Call)):
                for kw in c.keywords:
                    if kw.arg == "source_user_declared" and isinstance(kw.value, ast.Constant):
                        found.append((fn.name, ast.unparse(c.func), kw.value.value))
        assert sorted(set(found)) == sorted({
            ("_assemble", "build_stock_research_evidence", True),
            ("_assemble", "build_local_lookup_result", True),
            ("_assemble_twse", "build_local_lookup_result", False),                       # VM 層與證據層一致為 False
            ("_assemble_twse", "build_stock_research_evidence_from_assembly", False),
            ("_assemble_finmind", "build_local_lookup_result", False),                    # R23.136：唯一新增的 False 站點（FinMind 帳號取得精確分支）
            ("_assemble_finmind", "build_stock_research_evidence", False),
            ("_empty_result", "build_local_lookup_result", True)})

    def test_declared_flag_behaviour_positive_and_negative_controls(self, world):
        """行為控制：11549 精確分支→VM 與證據皆非聲明；舊式英文分支→兩層皆聲明；任何近似／混合／未知格式不得得到 ok（更不得得到 False 的成功結果）。"""
        _tw_world(world)
        plain, ev = _run_ev(world, _query(symbol="2330"))
        assert plain.vm.source_text == f"來源 {_TW_SOURCE}" and ev.source_user_declared is False
        _put(world, name="b.csv")                                                         # 舊式英文歷史 CSV
        lp, lev = _run_ev(world, _query(filename="b.csv"))
        assert lp.vm.source_text.endswith("｜使用者自述，未經系統驗證") and lev.source_user_declared is True
        assert lev.price_basis == "unadjusted_declared" and lev.source_label == SOURCE_LOCAL_IMPORT
        for label, (header, row) in self._variants().items():                             # 任意其他格式：絕不成功
            _put(world, name="c.csv", data=_tw_csv([row], header=header))
            r, e = _run_ev(world, _query(filename="c.csv", symbol="2330"))
            assert r.ok is False and e is None, label
        _put(world, name="d.csv", data=b"foo,bar\n1,2\n")                                # 未知格式（無任何已知欄名）
        r, e = _run_ev(world, _query(filename="d.csv", symbol="2330"))
        assert r.ok is False and e is None

    def test_twse_modules_are_imported_only_by_exact_public_names(self):
        tree = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
        got = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module in ("src.data.stock.twse_daily_ohlcv", "src.services.stock_research_source_adapter"):
                assert n.level == 0 and all(a.asname is None for a in n.names)
                got.setdefault(n.module, set()).update(a.name for a in n.names)
        assert got == {"src.data.stock.twse_daily_ohlcv": {"parse_twse_daily_ohlcv_csv"},
                       "src.services.stock_research_source_adapter": {"assemble_twse_source_facts"}}

    def test_twse_path_uses_literal_unverified_inputs_and_unknown_fetch_time(self):
        body = ast.unparse(next(n for n in ast.walk(ast.parse(SVC_PATH.read_text(encoding="utf-8")))
                                if isinstance(n, ast.FunctionDef) and n.name == "_assemble_twse"))
        assert "fetched_at=None" in body and "basis_verified" not in body and "st_mtime" not in body
        assert "fillna" not in body and "or 0" not in body

    def test_legacy_dispatch_is_the_only_change_in_assemble(self):
        fn = next(n for n in ast.walk(ast.parse(SVC_PATH.read_text(encoding="utf-8"))) if isinstance(n, ast.FunctionDef) and n.name == "_assemble")
        head = [ast.unparse(s) for s in fn.body[:3]]
        assert head[0] == "kind = _header_kind(data)"
        assert ast.unparse(fn.body[3]).startswith("imp = parse_local_ohlcv_csv(data, symbol, today=today)")
