"""tests/test_stock_local_lookup_finmind.py — 本機免費 FinMind 帳號查一檔（`finmind_query`；#1199 R23.136）。

對應 `src/services/stock_local_lookup_service.py` 內的私有實作（`_finmind_lookup`／`_assemble_finmind`／`_finmind_from_result`／`_finmind_missing`／`_taipei_seconds`）；
入口是既有薄入口 `run_local_lookup_with_research_evidence`（public surface 仍恰三個）。移植並改寫自 A 的 R23.135 候選測試（零連線、合成資料）。
⛔ 全離線：autouse 封鎖 socket 與 `requests`，並在結束時斷言 0 次連線嘗試；取數一律走注入的假 `fetch_stock_latest_ohlcv`，
或「真 `fetch_stock_latest_ohlcv`＋假 `finmind_get`」，或「真 L1＋真嚴格 `finmind_get`＋假 Session」。`FINMIND_TOKEN` 值是本檔自創的哨兵字串，從不真實。
資料列皆為**合成**（數字由公式自創，非真實行情）。
"""
from __future__ import annotations

import ast
import dataclasses
import socket
from collections.abc import Mapping
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

from shared.ui2_contract import local_lookup_request as REQ
from shared.ui2_contract.local_lookup_request import (
    OP_FINMIND_QUERY, REASON_BAD_REQUEST, REASON_BIND_NOT_LOOPBACK, REASON_CREDENTIAL_MISSING, REASON_FETCH_REJECTED,
    REASON_FETCH_TRANSIENT, REASON_HOSTED_RUNTIME, REASON_HOST_NOT_LOOPBACK, REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT,
    REASON_PARSE_FAILED, REASON_PROXY_HEADERS_PRESENT, LocalLookupRequest, LocalLookupResponse, build_local_proof,
)
from shared.ui2_contract.local_lookup_result import FINMIND_LOOKBACK_DAYS as L0_LOOKBACK_DAYS, TEXT_FINMIND_NO_DATA
from shared.ui2_contract.quote_view import QuoteViewState
from shared.ui2_contract.stock_research_evidence import (
    LIMITATION_FINMIND_VOLUME_UNIT, SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT, SOURCE_LABEL_FINMIND_STOCK_PRICE,
)
from src.compute.strategy.stock_research_facts import LIMITATION_BASIS_UNVERIFIED
from src.data.core import finmind_client as fc
from src.data.stock import stock_latest_ohlcv as l1
from src.services import stock_local_lookup_service as svc

ROOT = Path(__file__).resolve().parent.parent
SVC_PATH = Path(svc.__file__)
TOKEN = "TOKEN-SENTINEL-b83f0a1c"
NOW = datetime(2026, 11, 27, 8, 30, tzinfo=timezone.utc)          # 台北 11-27 16:30
LAST_BAR = date(2026, 11, 26)
PROOF = build_local_proof("127.0.0.1", {"Host": "localhost:8501"})
ENV_OK = {"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": TOKEN}
KW = dict(now=NOW, os_name="posix", cwd="/home/someone", repo_root=str(ROOT))
FM_LABEL = "FinMind 資料集 TaiwanStockPrice（您的帳號取得）"
FM_UNIT = "量為資料來源回傳的原值，單位未經系統驗證。"
FORBIDDEN_WORDS = ("使用者聲明", "使用者自述", "聲明", "自述", "查無", "停牌", "無成交", "無交易", "已驗證", "官方", "保證", "raw_http")


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return f
    monkeypatch.setattr(socket.socket, "connect", _boom("connect"))
    monkeypatch.setattr(socket.socket, "connect_ex", _boom("connect_ex"))
    monkeypatch.setattr(socket, "create_connection", _boom("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _boom("getaddrinfo"))
    import requests
    monkeypatch.setattr(requests.sessions.Session, "request", _boom("Session.request"))
    monkeypatch.setattr(requests, "get", _boom("requests.get"))
    yield
    assert attempts == [], f"測試期間出現連線嘗試：{attempts}"


# ───────────────────────── 合成資料與假物件 ─────────────────────────

def synth_rows(n: int, last: date = LAST_BAR, sid: str = "0050") -> list[dict]:
    """合成 n 根日K（⚠️ 合成：close_i = 100 + 0.1*i，open/high/low 由 close 推；量 = 1000 + i）。"""
    rows = []
    for i in range(n):
        d = last - timedelta(days=n - 1 - i)
        c = round(100 + 0.1 * i, 4)
        rows.append({"date": d.isoformat(), "stock_id": sid, "Trading_Volume": 1000 + i,
                     "open": round(c - 0.2, 4), "max": round(c + 1.0, 4), "min": round(c - 1.0, 4), "close": c})
    return rows


class FakeFinmind:
    """假 `finmind_get`（含 strict 參數）：回指定 df，可往 failed 追加固定短碼。"""

    def __init__(self, rows=None, failed_entries=()):
        self.df = pd.DataFrame(rows) if rows else pd.DataFrame()
        self.failed_entries, self.calls = failed_entries, []

    def __call__(self, dataset, *, data_id=None, start_date=None, end_date=None, token="", timeout=20, retries=1,
                 failed=None, strict=False):
        self.calls.append(dict(dataset=dataset, data_id=data_id, token=token, timeout=timeout, strict=strict,
                               start_date=start_date, end_date=end_date))
        if failed is not None:
            failed.extend(self.failed_entries)
        return self.df


class RecordingFetch:
    """假 `fetch_stock_latest_ohlcv`：記錄呼叫；回傳指定結果或丟例外。"""

    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.calls = result, exc, []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if self.exc is not None:
            raise self.exc
        return self.result


class SpyEnv(Mapping):
    """記錄被讀取的鍵：證明在閘門通過前沒有碰 FINMIND_TOKEN。"""

    def __init__(self, data):
        self._d, self.reads = dict(data), []

    def __getitem__(self, k):
        self.reads.append(k)
        return self._d[k]

    def get(self, k, default=None):
        self.reads.append(k)
        return self._d.get(k, default)

    def __iter__(self):
        return iter(self._d)

    def __len__(self):
        return len(self._d)


def real_fetch_with(monkeypatch, rows=None, failed_entries=()):
    """真 `fetch_stock_latest_ohlcv`＋假 `finmind_get`（L1 內的名稱）。"""
    fake = FakeFinmind(rows, failed_entries)
    monkeypatch.setattr(l1, "finmind_get", fake)
    return fake


def install_fetch(monkeypatch, fetch):
    monkeypatch.setattr(svc, "fetch_stock_latest_ohlcv", fetch)
    return fetch


def make_request(symbol="0050", proof=PROOF):
    return LocalLookupRequest(OP_FINMIND_QUERY, proof, symbol=symbol)


def run(symbol="0050", proof=PROOF, **over):
    """薄入口（對 app_ui2 唯一的入口）。"""
    kw = dict(KW)
    kw.update(over)
    kw.setdefault("environ", dict(ENV_OK))
    return svc.run_local_lookup_with_research_evidence(make_request(symbol, proof), **kw)


def run_ev(symbol="0050", proof=PROOF, **over):
    kw = dict(KW)
    kw.update(over)
    kw.setdefault("environ", dict(ENV_OK))
    return svc.run_local_lookup_with_evidence(make_request(symbol, proof), **kw)


def cell(vm, key):
    return next(c for c in (vm.ohlcv + vm.indicators) if c.key == key)


def surface(r):
    """回應上所有人看得到的字串（repr 含 VM 全部顯示字串與證據區）。"""
    return repr(r) + repr(r.vm) + repr(getattr(r.vm, "research_evidence", None))


# ───────────────────────── 預設關閉與隔離（先於 token、先於網路）─────────────────────────

class TestGates:
    @pytest.mark.parametrize("flag", [None, "", "0", "true", "True", "yes", "1 ", " 1", "01", "11", "on"])
    def test_flag_must_be_exactly_one(self, monkeypatch, flag):
        env = SpyEnv({"FINMIND_TOKEN": TOKEN, **({} if flag is None else {"UI2_LOCAL_FINMIND": flag})})
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ=env)
        assert (r.ok, r.reason_code, r.vm, r.op) == (False, REASON_NOT_ENABLED, None, OP_FINMIND_QUERY)
        assert f.calls == [] and "FINMIND_TOKEN" not in env.reads          # 先於讀 token、先於 fetch

    @pytest.mark.parametrize("os_name", ["nt", "java", "", 5])
    def test_non_posix_not_enabled(self, monkeypatch, os_name):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(os_name=os_name)
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    @pytest.mark.parametrize("proof,code", [
        (build_local_proof("0.0.0.0", {"Host": "localhost"}), REASON_BIND_NOT_LOOPBACK),
        (build_local_proof(None, {"Host": "localhost"}), REASON_BIND_NOT_LOOPBACK),
        (build_local_proof("127.0.0.1", None), REASON_NO_REQUEST_CONTEXT),
        (build_local_proof("127.0.0.1", {"Host": "example.com"}), REASON_HOST_NOT_LOOPBACK),
        (build_local_proof("127.0.0.1", {"X-Foo": "1"}), REASON_HOST_NOT_LOOPBACK),
        (build_local_proof("127.0.0.1", {"Host": "localhost", "X-Forwarded-For": "1.2.3.4"}), REASON_PROXY_HEADERS_PRESENT),
        (build_local_proof("::1", {"Host": "[::1]:8501"}), None),
        (build_local_proof("localhost", {"Host": "127.0.0.1"}), None),
    ])
    def test_loopback_proof(self, monkeypatch, proof, code):
        env = SpyEnv(ENV_OK)
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(proof=proof, environ=env)
        if code is None:
            assert len(f.calls) == 1                                       # 合法 loopback 證明放行
        else:
            assert r.reason_code == code and f.calls == [] and "FINMIND_TOKEN" not in env.reads

    @pytest.mark.parametrize("kw,env_extra", [
        (dict(cwd="/mount/src/app"), {}),
        (dict(cwd="/mount/src"), {}),
        (dict(repo_root="/mount/src/my-repo"), {}),
        ({}, {"STREAMLIT_SHARING_MODE": "1"}),
        ({}, {"STREAMLIT_RUNTIME_ENV": "cloud"}),
    ])
    def test_hosted_negative_evidence(self, monkeypatch, kw, env_extra):
        env = SpyEnv({**ENV_OK, **env_extra})
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ=env, **kw)
        assert r.reason_code == REASON_HOSTED_RUNTIME and f.calls == [] and "FINMIND_TOKEN" not in env.reads

    @pytest.mark.parametrize("env_extra", [{"STREAMLIT_SHARING_MODE": ""}, {"STREAMLIT_RUNTIME_ENV": ""}])
    def test_empty_hosted_marker_is_not_hosted(self, monkeypatch, env_extra):
        f = install_fetch(monkeypatch, RecordingFetch())
        run(environ={**ENV_OK, **env_extra})
        assert len(f.calls) == 1

    def test_cwd_unavailable_is_hosted_fail_closed(self, monkeypatch):
        import os
        f = install_fetch(monkeypatch, RecordingFetch())
        monkeypatch.setattr(os, "getcwd", lambda: (_ for _ in ()).throw(OSError("gone")))
        r = svc.run_local_lookup_with_research_evidence(make_request(), environ=dict(ENV_OK), now=NOW, os_name="posix",
                                                        repo_root=str(ROOT))
        assert (r.ok, r.reason_code) == (False, REASON_HOSTED_RUNTIME) and f.calls == []

    @pytest.mark.parametrize("token", [None, "", "   ", "\t", 123, b"tok"])
    def test_missing_or_blank_token_is_credential_missing_not_not_enabled(self, monkeypatch, token):
        env = {"UI2_LOCAL_FINMIND": "1"} if token is None else {"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": token}
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ=env)
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_CREDENTIAL_MISSING, None) and f.calls == []   # 缺憑證不得冒稱「未啟用」

    @pytest.mark.parametrize("sym", ["abc", "50", "2330.TW", "２３３０", "23 30", "12345678", "A2330"])
    def test_invalid_symbol_never_fetches_and_never_reads_token(self, monkeypatch, sym):
        env = SpyEnv(ENV_OK)
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(symbol=sym, environ=env)
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_BAD_REQUEST, None) and f.calls == []
        assert "FINMIND_TOKEN" not in env.reads                           # 代號先於 token

    @pytest.mark.parametrize("over", [
        dict(environ=["not", "a", "mapping"]), dict(now=datetime(2026, 11, 27, 8, 30)), dict(cwd=123), dict(repo_root=b"x"),
    ])
    def test_bad_injected_types_are_bad_request_not_raise(self, monkeypatch, over):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(**over)
        assert (r.ok, r.reason_code, r.op) == (False, REASON_BAD_REQUEST, OP_FINMIND_QUERY) and f.calls == []

    @pytest.mark.parametrize("proof", [None, "proof", object(), object.__new__(REQ.LocalProof)])
    def test_bad_proof_is_bad_request(self, monkeypatch, proof):
        f = install_fetch(monkeypatch, RecordingFetch())
        req = make_request()
        object.__setattr__(req, "proof", proof)                            # 繞過 L0 驗證，模擬壞 proof
        r = svc.run_local_lookup_with_research_evidence(req, environ=dict(ENV_OK), **KW)
        assert r.reason_code == REASON_BAD_REQUEST and f.calls == []

    def test_check_order_flag_before_proof_before_hosted_before_symbol_before_token(self, monkeypatch):
        bad = build_local_proof("0.0.0.0", None)
        f = install_fetch(monkeypatch, RecordingFetch())
        assert run(proof=bad, environ={"FINMIND_TOKEN": TOKEN}).reason_code == REASON_NOT_ENABLED           # flag 關 + 壞 proof → 先判旗標
        assert run(proof=bad, environ={"UI2_LOCAL_FINMIND": "1"}).reason_code == REASON_BIND_NOT_LOOPBACK    # flag 開 + 壞 proof + 缺 token → proof 先於 token
        assert run(symbol="x", cwd="/mount/src/a").reason_code == REASON_HOSTED_RUNTIME                       # 託管 + 壞代號 → hosted 先於代號
        assert run(symbol="x", environ={"UI2_LOCAL_FINMIND": "1"}).reason_code == REASON_BAD_REQUEST         # 壞代號 + 缺 token → 代號先於 token
        assert f.calls == []

    def test_default_environ_is_real_environment_flag_off(self, monkeypatch):
        monkeypatch.delenv("UI2_LOCAL_FINMIND", raising=False)
        monkeypatch.delenv("UI2_LOCAL_OHLCV_DIR", raising=False)
        monkeypatch.setenv("FINMIND_TOKEN", TOKEN)
        f = install_fetch(monkeypatch, RecordingFetch())
        r = svc.run_local_lookup_with_research_evidence(make_request(), now=NOW, os_name="posix", cwd="/home/x", repo_root=str(ROOT))
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    def test_token_only_from_injected_environ(self, monkeypatch):
        monkeypatch.setenv("FINMIND_TOKEN", "REAL-ENV-TOKEN-MUST-NOT-LEAK")     # 真環境有值，但注入的 environ 沒有
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ={"UI2_LOCAL_FINMIND": "1"})
        assert r.reason_code == REASON_CREDENTIAL_MISSING and f.calls == []

    def test_all_three_public_entries_route_finmind_query_identically(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        a = svc.run_local_lookup(make_request(), environ=dict(ENV_OK), **KW)
        b, ev = svc.run_local_lookup_with_evidence(make_request(), environ=dict(ENV_OK), **KW)
        c = svc.run_local_lookup_with_research_evidence(make_request(), environ=dict(ENV_OK), **KW)
        assert a == b and a.ok and ev is not None and a.vm.research_evidence is None and c.vm.research_evidence is not None
        assert dataclasses.replace(c.vm, research_evidence=None) == a.vm


def run_list(proof=PROOF, **over):
    """薄入口、`list` 操作（R23.137 模式探知）。"""
    kw = dict(KW)
    kw.update(over)
    kw.setdefault("environ", dict(ENV_OK))
    return svc.run_local_lookup_with_research_evidence(LocalLookupRequest(REQ.OP_LIST, proof), **kw)


class TestModeProbe:
    """R23.137：L5 以 `list` 探知「目前是本機 FinMind 帳號模式」——無資料、不取數、不讀 token、不碰檔案系統；閘門與 `finmind_query` 同一組私有 helper。"""

    def test_finmind_only_list_is_ok_with_source_kind_and_nothing_else(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        env = SpyEnv(ENV_OK)
        r = run_list(environ=env)
        assert (r.op, r.ok, r.reason_code, r.filenames, r.vm, r.source_kind) == ("list", True, None, (), None, REQ.SOURCE_KIND_FINMIND_ACCOUNT)
        assert f.calls == [] and "FINMIND_TOKEN" not in env.reads            # 不取數、不讀 token

    def test_probe_works_without_a_token_credential_missing_is_decided_only_at_submit(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run_list(environ={"UI2_LOCAL_FINMIND": "1"})
        assert r.ok and r.source_kind == REQ.SOURCE_KIND_FINMIND_ACCOUNT and f.calls == []

    def test_probe_touches_no_file_system(self, monkeypatch):
        """只記錄「本執行緒」對檔案系統 API 的呼叫（不改變行為、不影響其他執行緒／pytest 內部）；探針本身應為 0 次。"""
        import builtins
        import os
        import threading
        me = threading.get_ident()
        seen: list[str] = []

        def wrap(mod, name):
            real = getattr(mod, name)

            def f(*a, **k):
                if threading.get_ident() == me and watching:
                    seen.append(name)
                return real(*a, **k)
            monkeypatch.setattr(mod, name, f)

        watching = False
        for name in ("scandir", "listdir", "stat", "lstat"):
            wrap(os, name)
        wrap(builtins, "open")
        install_fetch(monkeypatch, RecordingFetch())
        watching = True
        try:
            r = run_list(environ={"UI2_LOCAL_FINMIND": "1"}, cwd="/home/someone", repo_root="/home/other")
        finally:
            watching = False
        assert r.ok and r.source_kind == REQ.SOURCE_KIND_FINMIND_ACCOUNT
        assert seen == [] or set(seen) <= {"stat", "lstat"}, seen          # 不開檔、不列目錄；（共用 helper `_resolve_roots` 的 resolve 可能 lstat，不算讀資料夾內容）
        assert not {"scandir", "listdir", "open"} & set(seen)

    @pytest.mark.parametrize("flag", [None, "", "0", "true", "True", "yes", "1 ", " 1", "01", "11", "on"])
    def test_flag_must_be_exactly_one(self, monkeypatch, flag):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run_list(environ={"FINMIND_TOKEN": TOKEN, **({} if flag is None else {"UI2_LOCAL_FINMIND": flag})})
        assert (r.ok, r.reason_code, r.source_kind) == (False, REASON_NOT_ENABLED, None) and f.calls == []

    @pytest.mark.parametrize("csv_value", ["/some/dir", " ", "x"])
    def test_both_flags_fail_closed_for_list(self, monkeypatch, csv_value):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run_list(environ={"UI2_LOCAL_OHLCV_DIR": csv_value, "UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": TOKEN})
        assert (r.ok, r.reason_code, r.filenames) == (False, REASON_NOT_ENABLED, ()) and f.calls == []
        assert r.source_kind == REQ.SOURCE_KIND_FINMIND_ACCOUNT                          # R23.138 G1：FinMind 旗標精確為 "1"＝FinMind 模式的失敗（L5 畫 FinMind 灰字，不出現「日K檔」）

    def test_empty_csv_value_does_not_count_as_a_second_flag(self, monkeypatch):
        install_fetch(monkeypatch, RecordingFetch())
        assert run_list(environ={"UI2_LOCAL_OHLCV_DIR": "", "UI2_LOCAL_FINMIND": "1"}).ok

    @pytest.mark.parametrize("os_name", ["nt", "java", "", 5])
    def test_non_posix_not_enabled(self, os_name):
        r = run_list(os_name=os_name)
        assert (r.ok, r.reason_code) == (False, REASON_NOT_ENABLED)

    @pytest.mark.parametrize("proof,code", [
        (build_local_proof("0.0.0.0", {"Host": "localhost"}), REASON_BIND_NOT_LOOPBACK),
        (build_local_proof("127.0.0.1", None), REASON_NO_REQUEST_CONTEXT),
        (build_local_proof("127.0.0.1", {"Host": "example.com"}), REASON_HOST_NOT_LOOPBACK),
        (build_local_proof("127.0.0.1", {"Host": "localhost", "X-Forwarded-For": "1.2.3.4"}), REASON_PROXY_HEADERS_PRESENT),
    ])
    def test_loopback_proof_gates_the_probe_like_the_query(self, proof, code):
        assert run_list(proof=proof).reason_code == code and run(proof=proof).reason_code == code     # 同一組判定（無第二套）

    @pytest.mark.parametrize("kw,env_extra", [
        (dict(cwd="/mount/src/app"), {}), (dict(repo_root="/mount/src/my-repo"), {}),
        ({}, {"STREAMLIT_SHARING_MODE": "1"}), ({}, {"STREAMLIT_RUNTIME_ENV": "cloud"}),
    ])
    def test_hosted_negative_evidence_gates_the_probe(self, kw, env_extra):
        r = run_list(environ={**ENV_OK, **env_extra}, **kw)
        assert (r.ok, r.reason_code, r.source_kind) == (False, REASON_HOSTED_RUNTIME, REQ.SOURCE_KIND_FINMIND_ACCOUNT)

    def test_cwd_unavailable_fails_closed(self, monkeypatch):
        import os
        monkeypatch.setattr(os, "getcwd", lambda: (_ for _ in ()).throw(OSError("gone")))
        r = svc.run_local_lookup_with_research_evidence(LocalLookupRequest(REQ.OP_LIST, PROOF), environ=dict(ENV_OK), now=NOW,
                                                        os_name="posix", repo_root=str(ROOT))
        assert (r.ok, r.reason_code) == (False, REASON_HOSTED_RUNTIME)

    def test_csv_query_is_still_not_enabled_in_finmind_only_mode(self):
        r = svc.run_local_lookup_with_research_evidence(
            LocalLookupRequest("query", PROOF, symbol="0050", filename="a.csv"), environ=dict(ENV_OK), **KW)
        assert (r.ok, r.reason_code) == (False, REASON_NOT_ENABLED)

    def test_csv_only_list_is_unchanged_and_has_no_source_kind(self, tmp_path):
        d = tmp_path / "data"
        d.mkdir()
        (d / "a.csv").write_text("x", encoding="utf-8")
        r = run_list(environ={"UI2_LOCAL_OHLCV_DIR": str(d)}, cwd=str(tmp_path / "elsewhere-not-needed"), repo_root=str(ROOT))
        assert r.source_kind is None                                                      # CSV 回應沒有來源種類標記（不論成功與否）

    def test_all_three_public_entries_route_the_probe_identically(self):
        a = svc.run_local_lookup(LocalLookupRequest(REQ.OP_LIST, PROOF), environ=dict(ENV_OK), **KW)
        b, ev = svc.run_local_lookup_with_evidence(LocalLookupRequest(REQ.OP_LIST, PROOF), environ=dict(ENV_OK), **KW)
        c = run_list()
        assert a == b == c and ev is None and a.source_kind == REQ.SOURCE_KIND_FINMIND_ACCOUNT

    def test_probe_function_is_gated_before_returning_ok_and_never_fetches_or_reads_the_token(self):
        fn = _fn("_finmind_mode_probe")
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        assert "fetch_stock_latest_ohlcv" not in names and "ENV_FINMIND_TOKEN" not in names and "parse_ticker_input" not in names
        calls = {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert {"_check_proof", "_hosted", "_resolve_roots"} <= calls and not calls & {"open", "print", "fetch_stock_latest_ohlcv"}
        ok_line = min(n.lineno for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "LocalLookupResponse")
        for gate in ("ENV_LOCAL_FINMIND", "ENV_LOCAL_OHLCV_DIR", "_check_proof", "_hosted"):
            assert min(n.lineno for n in ast.walk(fn) if (isinstance(n, ast.Name) and n.id == gate)) < ok_line, gate
        assert not [n for n in ast.walk(fn) if isinstance(n, ast.Attribute) and n.attr in ("scandir", "listdir", "stat", "open", "read_text")]


class TestListFailureCarriesFinmindModeOnly:
    """R23.138 G1：FinMind 旗標精確為 "1" 時，list 的**失敗**回應也帶 `source_kind`（讓 L5 畫 FinMind 灰字）；旗標關／僅 CSV 旗標時 `source_kind` 為 None，回應逐位元同舊。
    判定 FinMind 旗標時只讀旗標一個名稱：不讀 token、不取數、不連網、不碰檔案系統。"""

    FAILURES = {
        "hosted": dict(kw=dict(), env={"STREAMLIT_SHARING_MODE": "1"}, code=REASON_HOSTED_RUNTIME),
        "loopback_bind": dict(kw=dict(proof=build_local_proof("0.0.0.0", {"Host": "localhost"})), env={}, code=REASON_BIND_NOT_LOOPBACK),
        "host_not_loopback": dict(kw=dict(proof=build_local_proof("127.0.0.1", {"Host": "example.com"})), env={}, code=REASON_HOST_NOT_LOOPBACK),
        "proxy_header": dict(kw=dict(proof=build_local_proof("127.0.0.1", {"Host": "localhost", "X-Forwarded-For": "1.2.3.4"})), env={}, code=REASON_PROXY_HEADERS_PRESENT),
        "no_request_context": dict(kw=dict(proof=build_local_proof("127.0.0.1", None)), env={}, code=REASON_NO_REQUEST_CONTEXT),
    }

    @pytest.mark.parametrize("name", sorted(FAILURES))
    def test_finmind_flag_failures_carry_the_mode_and_read_no_token(self, monkeypatch, name):
        f = install_fetch(monkeypatch, RecordingFetch())
        spec = self.FAILURES[name]
        env = SpyEnv({**ENV_OK, **spec["env"]})
        r = run_list(environ=env, **spec["kw"])
        assert (r.op, r.ok, r.reason_code, r.filenames, r.vm, r.finmind_outcome) == ("list", False, spec["code"], (), None, None)
        assert r.source_kind == REQ.SOURCE_KIND_FINMIND_ACCOUNT
        assert "FINMIND_TOKEN" not in env.reads and f.calls == []                       # 不讀 token、不取數

    def test_both_flags_conflict_carries_the_mode_and_reads_no_token(self, monkeypatch, tmp_path):
        f = install_fetch(monkeypatch, RecordingFetch())
        env = SpyEnv({**ENV_OK, "UI2_LOCAL_OHLCV_DIR": str(tmp_path)})
        r = run_list(environ=env)
        assert (r.ok, r.reason_code, r.source_kind) == (False, REASON_NOT_ENABLED, REQ.SOURCE_KIND_FINMIND_ACCOUNT)
        assert "FINMIND_TOKEN" not in env.reads and f.calls == []

    def test_failure_paths_touch_no_network_and_no_file_system(self, monkeypatch):
        import builtins
        import os
        import threading
        me, seen = threading.get_ident(), []
        for mod, name in ((os, "scandir"), (os, "listdir"), (builtins, "open")):
            real = getattr(mod, name)
            monkeypatch.setattr(mod, name, lambda *a, _r=real, _n=name, **k: (seen.append(_n) if threading.get_ident() == me else None, _r(*a, **k))[1])
        f = install_fetch(monkeypatch, RecordingFetch())
        for spec in self.FAILURES.values():
            run_list(environ={**ENV_OK, **spec["env"]}, **spec["kw"])
        assert seen == [] and f.calls == []

    @pytest.mark.parametrize("name", sorted(FAILURES))
    def test_csv_only_flag_failures_are_bit_identical_to_the_old_responses(self, name, tmp_path):
        spec = self.FAILURES[name]
        r = run_list(environ={"UI2_LOCAL_OHLCV_DIR": str(tmp_path), **spec["env"]}, **spec["kw"])
        assert r == LocalLookupResponse(op=REQ.OP_LIST, ok=False, reason_code=spec["code"]) and r.source_kind is None

    @pytest.mark.parametrize("name", sorted(FAILURES))
    def test_flag_off_failures_are_bit_identical_to_the_old_responses(self, name):
        spec = self.FAILURES[name]
        env = {"FINMIND_TOKEN": TOKEN, **spec["env"]}
        r = run_list(environ=env, **spec["kw"])
        assert r.source_kind is None and r.ok is False
        if name != "hosted":                                                            # 旗標關：先於閘門即 not_enabled
            assert r.reason_code == REASON_NOT_ENABLED

    def test_non_exact_finmind_flag_values_never_carry_the_mode(self):
        for v in ("", "0", "true", "1 ", " 1", "01", "yes"):
            r = run_list(environ={"UI2_LOCAL_FINMIND": v, "STREAMLIT_SHARING_MODE": "1"})
            assert r.source_kind is None, v

    def test_query_and_finmind_query_failures_never_carry_source_kind(self, tmp_path):
        for req in (LocalLookupRequest("query", PROOF, symbol="0050", filename="a.csv"), LocalLookupRequest(REQ.OP_FINMIND_QUERY, PROOF, symbol="0050")):
            r = svc.run_local_lookup_with_research_evidence(req, environ={**ENV_OK, "STREAMLIT_SHARING_MODE": "1"}, **KW)
            assert r.ok is False and r.source_kind is None

    def test_bad_request_list_failure_in_finmind_mode_also_carries_the_mode(self):
        r = svc.run_local_lookup_with_research_evidence(LocalLookupRequest(REQ.OP_LIST, PROOF), environ=dict(ENV_OK), now="x", os_name="posix")
        assert (r.ok, r.reason_code, r.source_kind) == (False, REASON_BAD_REQUEST, REQ.SOURCE_KIND_FINMIND_ACCOUNT)


    def test_the_wrapper_reads_only_the_flag_name_and_never_the_token_the_fetch_or_the_file_system(self):
        fn = _fn("_run_local_lookup")
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        assert "ENV_FINMIND_TOKEN" not in names and "fetch_stock_latest_ohlcv" not in names and "ENV_LOCAL_FINMIND" in names
        calls = {n.func.id for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not calls & {"open", "print", "fetch_stock_latest_ohlcv", "_controlled_dir", "_open_dir", "_list_names", "_read_bytes"}
        assert not [n for n in ast.walk(fn) if isinstance(n, ast.Attribute) and n.attr in ("scandir", "listdir", "stat", "open", "read_text", "getcwd")]
        guard = [n for n in ast.walk(fn) if isinstance(n, ast.If) and "OP_LIST" in ast.unparse(n.test) and "response.ok" in ast.unparse(n.test)]
        assert guard, "只在 list 失敗時才補 source_kind"


class TestMutualExclusion:
    """三態互斥（關／CSV／FinMind）：兩個旗標同時設定 → fail closed（不取數、不讀 token）。"""

    @pytest.mark.parametrize("csv_dir", ["/some/dir", "x", " ", "/"])
    def test_both_flags_set_rejects_finmind_without_reading_token_or_fetching(self, monkeypatch, csv_dir):
        env = SpyEnv({**ENV_OK, "UI2_LOCAL_OHLCV_DIR": csv_dir})
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ=env)
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_NOT_ENABLED, None) and f.calls == []
        assert "FINMIND_TOKEN" not in env.reads

    def test_empty_csv_value_is_not_set(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        run(environ={**ENV_OK, "UI2_LOCAL_OHLCV_DIR": ""})
        assert len(f.calls) == 1                                          # 空字串＝CSV 旗標關（與既有 CSV 路徑同義）

    def test_csv_flag_only_does_not_enable_finmind(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ={"UI2_LOCAL_OHLCV_DIR": "/some/dir", "FINMIND_TOKEN": TOKEN})
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    def test_token_only_does_not_enable_finmind(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        r = run(environ={"FINMIND_TOKEN": TOKEN})
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    @pytest.mark.parametrize("op", ["list", "query"])
    def test_csv_ops_are_also_rejected_when_both_flags_are_set(self, monkeypatch, tmp_path, op):
        env = SpyEnv({**ENV_OK, "UI2_LOCAL_OHLCV_DIR": str(tmp_path)})
        f = install_fetch(monkeypatch, RecordingFetch())
        req = (LocalLookupRequest("list", PROOF) if op == "list"
               else LocalLookupRequest("query", PROOF, symbol="0050", filename="a.csv"))
        r = svc.run_local_lookup(req, environ=env, **KW)
        assert (r.ok, r.reason_code, r.op) == (False, REASON_NOT_ENABLED, op) and f.calls == []
        assert "FINMIND_TOKEN" not in env.reads

    @pytest.mark.parametrize("flag", [None, "", "0", "true", " 1", "1 "])
    def test_csv_ops_unchanged_when_finmind_flag_is_not_exactly_one(self, tmp_path, flag):
        (tmp_path / "a.csv").write_text("date,open,high,low,close,volume\n2026-11-26,1,2,0.5,1.5,100\n", encoding="utf-8")
        env = {"UI2_LOCAL_OHLCV_DIR": str(tmp_path), **({} if flag is None else {"UI2_LOCAL_FINMIND": flag})}
        r = svc.run_local_lookup(LocalLookupRequest("list", PROOF), environ=env, now=NOW, os_name="posix", cwd="/home/someone",
                                 repo_root=str(ROOT))
        assert r.ok is True and r.filenames == ("a.csv",)


# ───────────────────────── 呼叫 fetch 的契約 ─────────────────────────

class TestFetchContract:
    def test_arguments(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        run(symbol=" 0050 ")
        (args, kwargs), = f.calls
        assert args == ("0050",) and isinstance(args[0], str)
        assert kwargs["strict"] is True and kwargs["token"] == TOKEN
        assert kwargs["lookback_days"] == svc.FINMIND_LOOKBACK_DAYS == 400
        assert kwargs["timeout"] == svc.FINMIND_TIMEOUT_SECONDS <= fc.STRICT_MAX_TIMEOUT_SECONDS
        assert kwargs["now"] == NOW and kwargs["today"] == date(2026, 11, 27)
        assert sorted(kwargs) == ["lookback_days", "now", "strict", "timeout", "today", "token"]

    def test_today_is_taipei_day(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        run(now=datetime(2026, 11, 27, 17, 0, tzinfo=timezone.utc))
        assert f.calls[0][1]["today"] == date(2026, 11, 28)

    def test_token_is_stripped(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch())
        run(environ={**ENV_OK, "FINMIND_TOKEN": f"  {TOKEN}\n"})
        assert f.calls[0][1]["token"] == TOKEN

    def test_exactly_one_fetch_per_thin_entry_call(self, monkeypatch):
        f = install_fetch(monkeypatch, RecordingFetch(None))
        run()
        assert len(f.calls) == 1
        run()
        assert len(f.calls) == 2                                           # 無狀態、無 cache：每次呼叫各取一次（事件式提交由 L5 負責）

    def test_single_call_even_on_failure_no_retry_no_fallback(self, monkeypatch):
        fake = real_fetch_with(monkeypatch, failed_entries=[fc.FINMIND_STRICT_TRANSIENT])
        r = run()                                     # 真 fetch_stock_latest_ohlcv
        assert r.reason_code == REASON_FETCH_TRANSIENT and len(fake.calls) == 1
        assert fake.calls[0]["strict"] is True and fake.calls[0]["dataset"] == "TaiwanStockPrice"
        assert fake.calls[0]["token"] == TOKEN and fake.calls[0]["data_id"] == "0050"

    def test_default_fetch_is_the_l1_function(self):
        assert svc.fetch_stock_latest_ohlcv is l1.fetch_stock_latest_ohlcv


# ───────────────────────── 成功路徑 ─────────────────────────

class TestSuccess:
    def _ok(self, monkeypatch, n, **over):
        real_fetch_with(monkeypatch, synth_rows(n))
        return run(**over)

    def test_basic_payload_and_provenance(self, monkeypatch):
        r = self._ok(monkeypatch, 3)
        assert r.ok is True and r.reason_code is None and r.op == OP_FINMIND_QUERY and r.filenames == ()
        vm = r.vm
        assert vm.has_data and vm.state is QuoteViewState.OK and vm.symbol == "0050"
        assert vm.as_of_text == "資料日 2026-11-26"
        assert vm.fetched_at_text == "抓取時間 2026-11-27 16:30（台北時間）"          # F7（R23.137）：台北時間（真值轉換：08:30 UTC＝16:30 台北；截到分）；≠ 資料日
        assert vm.source_text == f"來源 {FM_LABEL}"                               # 沒有「使用者自述」尾綴、沒有工程字樣 raw_http
        assert vm.close_text == "100.20"                                            # 合成：100 + 0.1*2
        assert [cell(vm, k).value_text for k in ("open", "high", "low", "close")] == ["100.00", "101.20", "99.20", "100.20"]
        assert vm.research_text == "🤖 研究解釋：尚未啟用 ⬜"                        # 研究解釋仍關閉（證據區是另一塊）

    def test_fetched_at_is_the_same_instant_in_taipei_time(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        r, ev = run_ev(now=datetime(2026, 11, 27, 8, 30, 45, 678901, tzinfo=timezone.utc))
        assert ev.fetched_at.utcoffset() == timedelta(hours=8)
        assert ev.fetched_at == datetime(2026, 11, 27, 8, 30, 45, tzinfo=timezone.utc)      # 同一時刻（截到秒）
        assert r.vm.fetched_at_text == "抓取時間 2026-11-27 16:30（台北時間）"      # F7：截到分（秒不顯示）；證據物件仍保留秒

    def test_fetched_at_crossing_midnight_taipei(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        r = run(now=datetime(2026, 11, 27, 17, 0, tzinfo=timezone.utc))                   # 台北 11-28 01:00
        assert r.vm.fetched_at_text == "抓取時間 2026-11-28 01:00（台北時間）"      # F7：跨日以台北日期為準

    def test_no_forbidden_wording_anywhere(self, monkeypatch):
        r = self._ok(monkeypatch, 3)
        text = surface(r)
        for w in FORBIDDEN_WORDS:
            assert w not in text, w
        assert LIMITATION_BASIS_UNVERIFIED in r.vm.notes and "日K非即時" in r.vm.notes and FM_UNIT in r.vm.notes

    def test_evidence_object_flags(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        r, ev = run_ev()
        assert r.ok and ev is not None
        assert ev.source_label == SOURCE_LABEL_FINMIND_LOCAL_ACCOUNT == FM_LABEL
        assert ev.source_user_declared is False and ev.price_basis_verified is False and ev.price_basis == "unverified"
        assert ev.symbol == "0050" and ev.as_of == "2026-11-26" and ev.staleness_days == 1
        assert ev.fetched_at == NOW and ev.fetched_at.utcoffset() == timedelta(hours=8)
        assert FM_UNIT in ev.limitations and LIMITATION_BASIS_UNVERIFIED in ev.limitations
        assert not [w for w in ("聲明", "使用者") if any(w in s for s in ev.limitations)]

    def test_vm_and_evidence_share_one_facts_object(self, monkeypatch):
        """VM 與證據來自同一次 `build_stock_research_facts`（恰一次）。"""
        real_fetch_with(monkeypatch, synth_rows(25))
        calls = []
        orig = svc.build_stock_research_facts

        def spy(*a, **k):
            out = orig(*a, **k)
            calls.append((out, k))
            return out
        monkeypatch.setattr(svc, "build_stock_research_facts", spy)
        evs = []
        orig_ev = svc.build_stock_research_evidence

        def spy_ev(facts, **kw):
            evs.append((facts, kw))
            return orig_ev(facts, **kw)
        monkeypatch.setattr(svc, "build_stock_research_evidence", spy_ev)
        r = run()
        assert r.ok and len(calls) == 1 and len(evs) == 1 and evs[0][0] is calls[0][0]
        assert calls[0][1]["basis_verified"] is False and calls[0][1]["basis_source"] == "unverified"
        assert evs[0][1]["source_user_declared"] is False and evs[0][1]["source_label"] == FM_LABEL

    def test_vm_and_evidence_agree_on_source(self, monkeypatch):
        vm = self._ok(monkeypatch, 3).vm
        assert vm.source_text == vm.research_evidence.source_text == f"來源 {FM_LABEL}"
        assert vm.research_evidence.fetched_at_text == vm.fetched_at_text == "抓取時間 2026-11-27 16:30（台北時間）"   # F7：VM 與證據區同一格式

    def test_one_bar_indicators_missing_not_zero(self, monkeypatch):
        vm = self._ok(monkeypatch, 1).vm
        assert vm.has_data and vm.close_text == "100.00"
        for k in ("ma20", "ma240", "bias20", "vol_ratio5"):
            c = cell(vm, k)
            assert c.is_missing and c.value_text == "⬜ 資料未備", k
        assert any("根數不足" in s for s in vm.research_evidence.limitations)

    def test_21_bars_ma20_and_bias_present_ma240_missing(self, monkeypatch):
        rows = synth_rows(21)
        real_fetch_with(monkeypatch, rows)
        vm = run().vm
        closes = [r["close"] for r in rows]
        ma20 = sum(closes[-20:]) / 20                                                # 獨立重算（不呼叫被測程式）
        assert not cell(vm, "ma20").is_missing and cell(vm, "ma20").value_text == f"{ma20:,.2f}"
        assert not cell(vm, "bias20").is_missing and cell(vm, "ma240").is_missing

    def test_240_bars_ma240_present(self, monkeypatch):
        rows = synth_rows(240)
        real_fetch_with(monkeypatch, rows)
        vm = run().vm
        closes = [r["close"] for r in rows]
        assert cell(vm, "ma240").value_text == f"{sum(closes[-240:]) / 240:,.2f}"
        assert not cell(vm, "ma20").is_missing and not cell(vm, "vol_ratio5").is_missing

    def test_true_zero_volume_is_shown_as_zero_not_missing(self, monkeypatch):
        rows = synth_rows(3)
        rows[-1]["Trading_Volume"] = 0                                              # 真 0（例如鎖死日）：照實顯示，與缺值可區分
        real_fetch_with(monkeypatch, rows)
        c = cell(run().vm, "volume")
        assert c.value_text == "0" and c.is_missing is False

    def test_stale_state(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        r = run(now=datetime(2026, 12, 20, 8, 30, tzinfo=timezone.utc))
        assert r.ok and r.vm.state is QuoteViewState.STALE and r.vm.has_data
        assert "資料正常" not in r.vm.chip_text

    def test_fresh_state_chip(self, monkeypatch):
        r = self._ok(monkeypatch, 3)
        assert r.vm.state is QuoteViewState.OK and r.vm.chip_text == "資料正常"

    def test_evidence_failure_keeps_price_volume_and_never_says_user_declared(self, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError("evidence-boom-sentinel")
        monkeypatch.setattr(svc, "build_stock_research_evidence", boom)
        r = self._ok(monkeypatch, 3)
        assert r.ok and r.vm.has_data and r.vm.research_evidence is None
        assert "evidence-boom-sentinel" not in repr(r)
        assert LIMITATION_BASIS_UNVERIFIED in r.vm.notes and FM_UNIT in r.vm.notes
        for w in FORBIDDEN_WORDS:
            assert w not in surface(r), w                                            # 證據組裝失敗回退：口徑句已預先換掉，不得出現「使用者聲明」
        _, ev = run_ev()
        assert ev is None

    def test_with_research_evidence_failure_keeps_price_volume_and_never_says_user_declared(self, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError("attach-boom-sentinel")
        monkeypatch.setattr(svc, "with_research_evidence", boom)
        r = self._ok(monkeypatch, 3)
        assert r.ok and r.vm.has_data and r.vm.research_evidence is None
        assert "attach-boom-sentinel" not in repr(r)
        for w in FORBIDDEN_WORDS:
            assert w not in surface(r), w

    def test_deterministic_and_stateless(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(25))
        assert run() == run()

    def test_symbol_normalisation_keeps_leading_zero_and_letters(self, monkeypatch):
        fake = real_fetch_with(monkeypatch, synth_rows(3, sid="00631L"))
        r = run(symbol="00631l")
        assert r.ok and r.vm.symbol == "00631L" and fake.calls[0]["data_id"] == "00631L"

    def test_returns_existing_response_type(self, monkeypatch):
        r = self._ok(monkeypatch, 3)
        assert type(r) is LocalLookupResponse and dataclasses.is_dataclass(r)

    def test_old_finmind_label_is_never_used_on_the_new_path(self, monkeypatch):
        r, ev = (lambda: (real_fetch_with(monkeypatch, synth_rows(3)), run_ev())[1])()
        assert SOURCE_LABEL_FINMIND_STOCK_PRICE not in surface(r) and ev.source_label != SOURCE_LABEL_FINMIND_STOCK_PRICE


# ───────────────────────── 失敗顯示可區分、且不洩漏 ─────────────────────────

class TestFailureMapping:
    def test_no_data_is_parse_failed_with_missing_vm(self, monkeypatch):
        real_fetch_with(monkeypatch, None)
        r = run()
        assert (r.ok, r.reason_code, r.op) == (False, REASON_PARSE_FAILED, OP_FINMIND_QUERY)
        assert r.finmind_outcome == "no_data"                                      # R23.138：封閉細分碼（L5 只依它選字）
        assert r.vm.state is QuoteViewState.MISSING and not r.vm.has_data and r.vm.close_text is None
        assert r.vm.ohlcv == () and r.vm.indicators == ()
        for w in FORBIDDEN_WORDS + ("下市", "稍後再試", "重試"):
            assert w not in surface(r), w                                          # 不稱查無／停牌／無成交；不給重試提示

    def test_invalid_data_is_missing_vm_without_retry_advice(self, monkeypatch):
        rows = synth_rows(3)
        rows[1]["close"] = None
        real_fetch_with(monkeypatch, rows)
        r = run()
        assert (r.ok, r.reason_code, r.finmind_outcome) == (False, REASON_PARSE_FAILED, "invalid_data")
        assert r.vm.state is QuoteViewState.MISSING and r.vm.close_text is None   # A 黃①：INVALID_DATA 不得與 transient 共用「請稍後再試」
        assert "稍後再試" not in surface(r) and "讀取失敗" not in surface(r)

    def test_all_zero_prices_invalid_data_is_missing_vm(self, monkeypatch):
        rows = synth_rows(3)
        rows[0].update(open=0.0, max=0.0, min=0.0, close=0.0)                      # 任一根價量全 0（即使在舊日期）整批 invalid_data
        real_fetch_with(monkeypatch, rows)
        r = run()
        assert (r.ok, r.reason_code, r.finmind_outcome) == (False, REASON_PARSE_FAILED, "invalid_data") and r.vm.state is QuoteViewState.MISSING

    @pytest.mark.parametrize("entry,code,outcome", [
        (fc.FINMIND_STRICT_TRANSIENT, REASON_FETCH_TRANSIENT, "transient"),
        (fc.FINMIND_STRICT_REJECTED, REASON_FETCH_REJECTED, "rejected"),
        (fc.FINMIND_STRICT_REFUSED, REASON_CREDENTIAL_MISSING, "refused"),                  # R23.138：與缺憑證同粗碼、細分碼不同
    ])
    def test_l1_failure_codes_map_to_dedicated_reason_codes_without_vm(self, monkeypatch, entry, code, outcome):
        real_fetch_with(monkeypatch, None, [entry])
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.op, r.finmind_outcome) == (False, code, None, OP_FINMIND_QUERY, outcome)

    def test_rejected_and_refused_are_never_not_enabled(self, monkeypatch):
        for entry in (fc.FINMIND_STRICT_REJECTED, fc.FINMIND_STRICT_REFUSED):
            real_fetch_with(monkeypatch, None, [entry])
            assert run().reason_code != REASON_NOT_ENABLED                         # A 黃②：401／缺憑證不得讀成「功能未啟用」

    def test_outcomes_are_pairwise_distinguishable(self, monkeypatch):
        shapes = {}
        for name, rows, failed in (("no_data", None, ()), ("transient", None, [fc.FINMIND_STRICT_TRANSIENT]),
                                   ("rejected", None, [fc.FINMIND_STRICT_REJECTED]),
                                   ("refused", None, [fc.FINMIND_STRICT_REFUSED]), ("ok", synth_rows(3), ())):
            real_fetch_with(monkeypatch, rows, failed)
            r = run()
            shapes[name] = (r.ok, r.reason_code, None if r.vm is None else r.vm.state)
        shapes["missing_token"] = (False, run(environ={"UI2_LOCAL_FINMIND": "1"}).reason_code, None)
        shapes["flag_off"] = (False, run(environ={"FINMIND_TOKEN": TOKEN}).reason_code, None)
        # R23.138：refused 與缺憑證的粗碼相同，但**細分碼不同**——加上 finmind_outcome 後全部態兩兩不同
        assert shapes["refused"] == shapes["missing_token"]
        full = {}
        for name, rows, failed in (("no_data", None, ()), ("transient", None, [fc.FINMIND_STRICT_TRANSIENT]),
                                   ("rejected", None, [fc.FINMIND_STRICT_REJECTED]),
                                   ("refused", None, [fc.FINMIND_STRICT_REFUSED]), ("ok", synth_rows(3), ())):
            real_fetch_with(monkeypatch, rows, failed)
            r = run()
            full[name] = (r.ok, r.reason_code, None if r.vm is None else r.vm.state, r.finmind_outcome)
        full["missing_token"] = (False, shapes["missing_token"][1], None, run(environ={"UI2_LOCAL_FINMIND": "1"}).finmind_outcome)
        full["flag_off"] = (False, shapes["flag_off"][1], None, run(environ={"FINMIND_TOKEN": TOKEN}).finmind_outcome)
        assert len(set(full.values())) == len(full), full
        assert full["refused"][3] == "refused" and full["missing_token"][3] == "credential_missing" and full["flag_off"][3] is None

    def test_fetch_raises_is_fetch_transient_without_text(self, monkeypatch):
        """R23.137（A 的 fetch_error）：fetch 拋例外 → 紅「讀取失敗，請稍後再試」（fetch_transient），不帶原文。"""
        install_fetch(monkeypatch, RecordingFetch(exc=RuntimeError(f"boom {TOKEN} REMOTE-TEXT")))
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, "fetch_error")   # 擲例外＝未知／非預期（≠ transient）
        for needle in (TOKEN, "REMOTE-TEXT", "boom"):
            assert needle not in surface(r)

    @pytest.mark.parametrize("junk", [None, "ok", 5, {"state": "ok"}, object()])
    def test_non_result_from_fetch_is_fetch_transient(self, monkeypatch, junk):
        install_fetch(monkeypatch, RecordingFetch(junk))
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, "fetch_error")

    def _ok_result(self, monkeypatch, sid="0050"):
        real_fetch_with(monkeypatch, synth_rows(3, sid=sid))
        return l1.fetch_stock_latest_ohlcv(sid, token=TOKEN, today=date(2026, 11, 27), now=NOW)

    def test_ok_result_with_other_symbol_is_rejected(self, monkeypatch):
        ok = self._ok_result(monkeypatch)
        install_fetch(monkeypatch, RecordingFetch(ok))
        r = run(symbol="2330")
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, "fetch_error")

    def test_ok_result_with_other_source_is_rejected(self, monkeypatch):
        ok = self._ok_result(monkeypatch)
        install_fetch(monkeypatch, RecordingFetch(dataclasses.replace(ok, source="Yahoo:^TWII")))
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, "fetch_error")

    def test_invalid_symbol_from_l1_is_bad_request(self, monkeypatch):
        res = l1._empty(l1.STATE_INVALID_SYMBOL, None, NOW, True, l1.ERR_INVALID_SYMBOL)
        install_fetch(monkeypatch, RecordingFetch(res))
        r = run()
        assert r.reason_code == REASON_BAD_REQUEST and r.finmind_outcome is None            # 代號不合：粗碼、無細分碼（L5 灰「無法使用」，不另編句）

    @pytest.mark.parametrize("code,outcome", [(l1.ERR_FETCH_EXCEPTION, "transient"), ("some_unknown_error_code", "fetch_error"), (None, "fetch_error"), ("", "fetch_error")])
    def test_fetch_exception_and_unknown_error_code_outcomes(self, monkeypatch, code, outcome):
        """A 黃C（實際接線 code 負控）：`fetch_exception`（L1 已接住例外）→ transient（沿 A 第二輪）；未知 error_code → fetch_error。兩者粗碼同為 fetch_transient。"""
        res = l1._empty(l1.STATE_FETCH_FAILED, "0050", NOW, True, code)
        install_fetch(monkeypatch, RecordingFetch(res))
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, outcome)

    def test_unknown_state_is_fetch_error_not_missing(self, monkeypatch):
        weird = dataclasses.replace(l1._empty(l1.STATE_NO_DATA, "0050", NOW, True, None), state="weird_state")
        install_fetch(monkeypatch, RecordingFetch(weird))
        r = run()
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_FETCH_TRANSIENT, None, "fetch_error")

    @pytest.mark.parametrize("state,outcome", [(l1.STATE_NO_DATA, "no_data"), (l1.STATE_INVALID_DATA, "invalid_data")])
    def test_no_data_and_invalid_data_states_are_missing_not_transient(self, monkeypatch, state, outcome):
        install_fetch(monkeypatch, RecordingFetch(l1._empty(state, "0050", NOW, True, None)))
        r = run()
        assert (r.ok, r.reason_code, r.finmind_outcome) == (False, REASON_PARSE_FAILED, outcome) and r.vm.state is QuoteViewState.MISSING
        assert "稍後再試" not in surface(r)

    def test_rejected_and_refused_error_codes_keep_their_dedicated_reason_codes(self, monkeypatch):
        for code, want, outcome in ((l1.ERR_FETCH_REJECTED, REASON_FETCH_REJECTED, "rejected"), (l1.ERR_FETCH_REFUSED, REASON_CREDENTIAL_MISSING, "refused"),
                                    (l1.ERR_FETCH_TRANSIENT, REASON_FETCH_TRANSIENT, "transient")):
            install_fetch(monkeypatch, RecordingFetch(l1._empty(l1.STATE_FETCH_FAILED, "0050", NOW, True, code)))
            r = run()
            assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, want, None, outcome)

    def test_malformed_ok_result_object_does_not_raise_and_is_missing(self, monkeypatch):
        """A 黃D：畸形偽造的 StockLatestOhlcv（缺欄位）不得讓入口 raise。"""
        real_fetch_with(monkeypatch, synth_rows(3))
        ok = l1.fetch_stock_latest_ohlcv("0050", token=TOKEN, today=date(2026, 11, 27), now=NOW)
        broken = dataclasses.replace(ok, latest=object())                     # latest 屬性缺失 → AttributeError（非 ValueError/TypeError）
        install_fetch(monkeypatch, RecordingFetch(broken))
        r = run()
        assert (r.ok, r.reason_code, r.finmind_outcome) == (False, REASON_PARSE_FAILED, "invalid_data") and r.vm.state is QuoteViewState.MISSING

    def test_assembly_failure_is_missing_not_ok(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))

        def boom(*a, **k):
            raise ValueError("assembly-sentinel")
        monkeypatch.setattr(svc, "build_stock_research_facts", boom)
        r = run()
        assert (r.ok, r.reason_code, r.finmind_outcome) == (False, REASON_PARSE_FAILED, "invalid_data") and r.vm.state is QuoteViewState.MISSING
        assert "assembly-sentinel" not in repr(r)

    def test_close_out_of_display_range_not_ok(self, monkeypatch):
        rows = synth_rows(3)
        for r_ in rows:
            r_.update(open=2_000_000.0, max=2_000_001.0, min=1_999_999.0, close=2_000_000.0)
        real_fetch_with(monkeypatch, rows)
        r = run()
        assert not r.ok and r.reason_code == REASON_PARSE_FAILED and not r.vm.has_data and r.finmind_outcome == "invalid_data"

    @pytest.mark.parametrize("scenario", ["ok", "no_data", "transient", "rejected", "refused", "invalid", "raises", "missing_token"])
    def test_token_never_in_any_returned_surface(self, monkeypatch, scenario):
        env = None
        if scenario == "ok":
            real_fetch_with(monkeypatch, synth_rows(25))
        elif scenario == "no_data":
            real_fetch_with(monkeypatch, None)
        elif scenario in ("transient", "rejected", "refused"):
            real_fetch_with(monkeypatch, None, [getattr(fc, f"FINMIND_STRICT_{scenario.upper()}")])
        elif scenario == "invalid":
            bad = synth_rows(3)
            bad[0]["open"] = -1
            real_fetch_with(monkeypatch, bad)
        elif scenario == "missing_token":
            env = {"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": "   "}
        else:
            install_fetch(monkeypatch, RecordingFetch(exc=RuntimeError(TOKEN)))
        r = run(**({} if env is None else {"environ": env}))
        for text in (repr(r), str(r), repr(r.vm), str(r.vm), repr(dataclasses.asdict(r))):
            assert TOKEN not in text

    def test_no_print_no_log(self, monkeypatch, capsys, caplog):
        caplog.set_level("DEBUG")
        for rows, failed in ((synth_rows(3), ()), (None, ()), (None, [fc.FINMIND_STRICT_REJECTED])):
            real_fetch_with(monkeypatch, rows, failed)
            run()
        out = capsys.readouterr()
        assert out.out == "" and out.err == "" and TOKEN not in caplog.text


class TestOutcomeTable:
    """A 第二輪 13 個結果碼 → 本實作的 (reason_code, vm 態, finmind_outcome) 對映表（R23.137／R23.138；一處列清，改動即紅燈）。
    13 碼＝ok／disabled／credential_missing／proof_failed／hosted／bad_symbol／bad_request／no_data／rejected／refused／invalid_data／transient／fetch_error；
    其中 L5 需區分的封閉子集（七個）進 `finmind_outcome`，其餘由粗碼（reason_code）表達、`finmind_outcome` 為 None。"""

    def _res(self, state, code=None):
        return l1._empty(state, "0050", NOW, True, code)

    @pytest.mark.parametrize("name,expected", [
        ("no_data", (REASON_PARSE_FAILED, QuoteViewState.MISSING, "no_data")),
        ("invalid_data", (REASON_PARSE_FAILED, QuoteViewState.MISSING, "invalid_data")),
        ("rejected", (REASON_FETCH_REJECTED, None, "rejected")),
        ("refused", (REASON_CREDENTIAL_MISSING, None, "refused")),
        ("transient", (REASON_FETCH_TRANSIENT, None, "transient")),
        ("fetch_exception", (REASON_FETCH_TRANSIENT, None, "transient")),
        ("unknown_error_code", (REASON_FETCH_TRANSIENT, None, "fetch_error")),
        ("unknown_state", (REASON_FETCH_TRANSIENT, None, "fetch_error")),
        ("invalid_symbol", (REASON_BAD_REQUEST, None, None)),
    ])
    def test_fetch_outcomes(self, monkeypatch, name, expected):
        res = {"no_data": self._res(l1.STATE_NO_DATA), "invalid_data": self._res(l1.STATE_INVALID_DATA),
               "rejected": self._res(l1.STATE_FETCH_FAILED, l1.ERR_FETCH_REJECTED),
               "refused": self._res(l1.STATE_FETCH_FAILED, l1.ERR_FETCH_REFUSED),
               "transient": self._res(l1.STATE_FETCH_FAILED, l1.ERR_FETCH_TRANSIENT),
               "fetch_exception": self._res(l1.STATE_FETCH_FAILED, l1.ERR_FETCH_EXCEPTION),
               "unknown_error_code": self._res(l1.STATE_FETCH_FAILED, "zzz"),
               "unknown_state": dataclasses.replace(self._res(l1.STATE_NO_DATA), state="zzz"),
               "invalid_symbol": self._res(l1.STATE_INVALID_SYMBOL)}[name]
        install_fetch(monkeypatch, RecordingFetch(res))
        r = run()
        assert (r.reason_code, None if r.vm is None else r.vm.state, r.finmind_outcome) == expected and r.ok is False

    def test_gate_outcomes(self, monkeypatch):
        install_fetch(monkeypatch, RecordingFetch())
        gates = (run(environ={"FINMIND_TOKEN": TOKEN}),                                                     # disabled
                 run(os_name="nt"),                                                                         # disabled（非 posix）
                 run(proof=build_local_proof("0.0.0.0", {"Host": "localhost"})),                            # proof_failed
                 run(cwd="/mount/src/x"),                                                                   # hosted
                 run(symbol="zz"),                                                                          # bad_symbol
                 run(now="x"))                                                                              # bad_request
        assert [g.reason_code for g in gates] == [REASON_NOT_ENABLED, REASON_NOT_ENABLED, REASON_BIND_NOT_LOOPBACK, REASON_HOSTED_RUNTIME,
                                                  REASON_BAD_REQUEST, REASON_BAD_REQUEST]
        assert all(g.finmind_outcome is None for g in gates)                                                # 閘門類只用粗碼（不洩漏是哪個檢查失敗）
        miss = run(environ={"UI2_LOCAL_FINMIND": "1"})
        assert (miss.reason_code, miss.finmind_outcome) == (REASON_CREDENTIAL_MISSING, "credential_missing")   # credential_missing（≠ disabled）

    def test_outcome_never_present_on_success_list_or_csv_responses(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        assert run().finmind_outcome is None and run().ok
        assert run_list().finmind_outcome is None

    def test_l0_lookback_mirror_equals_the_l1_default_and_the_l3_window(self):
        """F3 的查詢區間字樣由 L0 鏡像常數推得；L0 不得 import L1，故以此測試釘「三處相等」（改一處即紅燈）。"""
        assert L0_LOOKBACK_DAYS == l1.DEFAULT_LOOKBACK_DAYS == svc.FINMIND_LOOKBACK_DAYS
        assert f"近約 {l1.DEFAULT_LOOKBACK_DAYS} 天" in TEXT_FINMIND_NO_DATA

    def test_the_lookback_actually_sent_equals_the_window_named_in_the_copy(self, monkeypatch):
        fake = real_fetch_with(monkeypatch, None)
        run()
        call = fake.calls[-1]
        start, end = date.fromisoformat(call["start_date"]), date.fromisoformat(call["end_date"])
        assert (end - start).days == L0_LOOKBACK_DAYS                                                       # 實際送出的視窗 ＝ 文案所稱天數


# ───────────────────────── 端對端（真 L1＋真嚴格 finmind_get＋假 Session；零連線）─────────────────────────

class _Resp:
    def __init__(self, payload, status=200):
        self._p, self.status_code = payload, status

    def json(self):
        if isinstance(self._p, Exception):
            raise self._p
        return self._p


class _Session:
    made: list = []

    def __init__(self, resp):
        self.resp, self.calls, self.closed = resp, [], 0
        _Session.made.append(self)

    def get(self, url, **kw):
        self.calls.append(dict(url=url, **kw))
        if isinstance(self.resp, Exception):
            raise self.resp
        return self.resp

    def close(self):
        self.closed += 1


class TestEndToEndThroughRealStrictClient:
    def _install(self, monkeypatch, resp):
        _Session.made = []
        monkeypatch.setattr(fc, "_new_strict_session", lambda: _Session(resp))

    def test_success_chain_sends_exactly_one_fixed_url_request_with_bearer(self, monkeypatch):
        self._install(monkeypatch, _Resp({"status": 200, "data": synth_rows(30)}))
        r = run()
        assert r.ok and r.vm.source_text == f"來源 {FM_LABEL}" and r.vm.research_evidence is not None
        (s,) = _Session.made
        (call,) = s.calls
        assert call["url"] == "https://api.finmindtrade.com/api/v4/data" == fc.STRICT_ALLOWED_URL
        assert call["headers"]["Authorization"] == f"Bearer {TOKEN}" and TOKEN not in repr(call["params"])
        assert call["allow_redirects"] is False and call["verify"] is True and call["proxies"] == {}
        assert call["params"]["dataset"] == "TaiwanStockPrice" and call["params"]["data_id"] == "0050"
        assert s.closed == 1

    @pytest.mark.parametrize("resp,code", [
        (_Resp({"status": 401, "msg": "REMOTE-MSG"}, 401), REASON_FETCH_REJECTED),
        (_Resp({"status": 403, "msg": "REMOTE-MSG"}, 403), REASON_FETCH_REJECTED),
        (_Resp({"status": 402, "msg": "REMOTE-MSG"}, 402), REASON_FETCH_TRANSIENT),
        (_Resp({"status": 429, "msg": "REMOTE-MSG"}, 429), REASON_FETCH_TRANSIENT),
        (_Resp({"status": 500, "msg": "REMOTE-MSG"}, 500), REASON_FETCH_TRANSIENT),
        (_Resp({"status": 200, "data": [{"x": 1}]}, 302), REASON_FETCH_REJECTED),
        (RuntimeError("REMOTE-EXC TOKEN"), REASON_FETCH_TRANSIENT),
        (_Resp({"status": float("inf"), "data": [{"x": 1}]}), REASON_FETCH_REJECTED),        # R23.137 黃A：Infinity 不得 raise、不得可重試
        (_Resp({"status": float("nan")}), REASON_FETCH_REJECTED),
        (_Resp({"status": 10 ** 400}), REASON_FETCH_REJECTED),
        (_Resp({"status": "500"}), REASON_FETCH_REJECTED),
        (_Resp({"status": 200, "data": []}), REASON_PARSE_FAILED),                           # 真空表：缺值 vm，不是 rejected／transient
    ])
    def test_failure_chain_one_request_and_no_remote_text(self, monkeypatch, capsys, resp, code):
        self._install(monkeypatch, resp)
        r = run()
        assert (r.ok, r.reason_code) == (False, code)
        assert r.finmind_outcome == {REASON_FETCH_REJECTED: "rejected", REASON_FETCH_TRANSIENT: "transient", REASON_PARSE_FAILED: "no_data"}[code]
        assert len(_Session.made) == 1 and len(_Session.made[0].calls) == 1       # 單次、不重試、不 fallback
        out = capsys.readouterr()
        assert out.out == "" and out.err == ""
        for needle in ("REMOTE-MSG", "REMOTE-EXC", TOKEN):
            assert needle not in surface(r)

    def test_malformed_token_is_refused_before_sending_and_maps_to_credential_missing(self, monkeypatch):
        self._install(monkeypatch, _Resp({"status": 200, "data": synth_rows(3)}))
        r = run(environ={**ENV_OK, "FINMIND_TOKEN": "to ken"})                     # 含空白：L1 嚴格模式送出前拒絕
        assert (r.ok, r.reason_code, r.vm, r.finmind_outcome) == (False, REASON_CREDENTIAL_MISSING, None, "refused") and _Session.made == []   # 送出前拒絕（≠ 缺憑證 outcome）


# ───────────────────────── 靜態守衛（B 前置核查缺口）─────────────────────────

SVC_TREE = ast.parse(SVC_PATH.read_text(encoding="utf-8"))
SVC_SRC = SVC_PATH.read_text(encoding="utf-8")
FINMIND_FUNCS = ("_taipei_seconds", "_finmind_missing", "_assemble_finmind", "_finmind_from_result", "_finmind_lookup", "_finmind_mode_probe")


def _fn(name, tree=SVC_TREE):
    return next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)


def _production_py():
    out = []
    for base in ("src", "shared", "scripts", "infra", "mcp_server", "tools"):
        d = ROOT / base
        if d.is_dir():
            out += [p for p in d.rglob("*.py") if p.is_file()]
    out += [p for p in ROOT.glob("*.py") if p.is_file()]
    return sorted(out)


class TestStaticGuards:
    def test_exactly_one_finmind_fetch_call_site_in_all_of_production(self):
        sites = []
        for p in _production_py():
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for n in ast.walk(tree):
                if isinstance(n, ast.Call):
                    f = n.func
                    name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
                    if name == "fetch_stock_latest_ohlcv":
                        sites.append(p.relative_to(ROOT).as_posix())
        assert sites == ["src/services/stock_local_lookup_service.py"], sites
        fn = _fn("_finmind_lookup")
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id == "fetch_stock_latest_ohlcv"]
        assert len(calls) == 1 and {k.arg: ast.unparse(k.value) for k in calls[0].keywords}["strict"] == "True"
        assert not [n for n in ast.walk(SVC_TREE) if isinstance(n, ast.Call) and n is not calls[0]
                    and isinstance(n.func, ast.Name) and n.func.id == "fetch_stock_latest_ohlcv"]

    def test_fetch_is_after_every_gate_and_token_is_read_last(self):
        fn = _fn("_finmind_lookup")
        pos = {}
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                pos.setdefault(n.func.id, []).append(n.lineno)
            if isinstance(n, ast.Name):
                pos.setdefault(n.id, []).append(n.lineno)
        fetch_line = min(pos["fetch_stock_latest_ohlcv"])
        token_line = min(pos["ENV_FINMIND_TOKEN"])
        for gate in ("ENV_LOCAL_FINMIND", "ENV_LOCAL_OHLCV_DIR", "_check_proof", "_hosted", "parse_ticker_input"):
            assert min(pos[gate]) < token_line < fetch_line, gate                  # 旗標／互斥／proof／hosted／代號 → token → fetch
        assert len(pos["ENV_FINMIND_TOKEN"]) == 1                                  # token 只讀一處

    def test_token_only_read_from_injected_environ(self):
        names = [n for n in ast.walk(SVC_TREE) if isinstance(n, ast.Name) and n.id == "ENV_FINMIND_TOKEN" and isinstance(n.ctx, ast.Load)]
        assert len(names) == 1                                                      # 整個模組只有一處「使用」該常數（定義是 Store）
        idents = ({n.id for n in ast.walk(SVC_TREE) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(SVC_TREE) if isinstance(n, ast.Attribute)}
                  | {a.name for n in ast.walk(SVC_TREE) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
                  | {n.module for n in ast.walk(SVC_TREE) if isinstance(n, ast.ImportFrom) and n.module})            # 只看識別字（不含 docstring 文字）
        for banned in ("get_finmind_token", "secrets", "getenv", "load_dotenv", "get_secret"):
            assert banned not in idents, banned
        modules = {n.module for n in ast.walk(SVC_TREE) if isinstance(n, ast.ImportFrom) and n.module}
        assert not [m for m in modules if m.startswith("src.config") or m == "streamlit"]
        assert not [n for n in ast.walk(SVC_TREE) if isinstance(n, ast.Import)
                    and any(a.name.split(".")[0] in ("streamlit", "dotenv") for a in n.names)]
        reads = [n for n in ast.walk(_fn("_finmind_lookup")) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and n.func.attr == "get" and ast.unparse(n.func.value) == "env" and n.args
                 and ast.unparse(n.args[0]) == "ENV_FINMIND_TOKEN"]
        assert len(reads) == 1

    def test_finmind_names_are_absent_from_ui2_and_app_ui2(self):
        """UI 層不得碰取數與憑證：`fetch_stock_latest_ohlcv`／`finmind_get`／`finmind_client`／`stock_latest_ohlcv`／`FINMIND_TOKEN`／`strict=True` 不得出現。"""
        needles = ("fetch_stock_latest_ohlcv", "finmind_get", "finmind_client", "stock_latest_ohlcv", "FINMIND_TOKEN", "strict=True")
        files = [ROOT / "app_ui2.py", *(ROOT / "src" / "ui2").rglob("*.py")]
        assert len(files) > 3
        for p in files:
            t = p.read_text(encoding="utf-8")
            assert not [n for n in needles if n in t], (p.name, [n for n in needles if n in t])

    def test_flag_and_token_names_and_collision_free_env_name(self):
        assert (svc.ENV_LOCAL_FINMIND, svc.FINMIND_ENABLED_VALUE, svc.ENV_FINMIND_TOKEN) == ("UI2_LOCAL_FINMIND", "1", "FINMIND_TOKEN")
        for forbidden in ("run_local_lookup", "stock_local_lookup_service", "UI2_LOCAL_OHLCV_DIR"):
            assert forbidden not in svc.ENV_LOCAL_FINMIND                         # 不違反既有 scan_production 規則（env 名不得含這三串）
        offenders = [p.relative_to(ROOT).as_posix() for p in _production_py()
                     if p != SVC_PATH and "UI2_LOCAL_FINMIND" in p.read_text(encoding="utf-8", errors="ignore")]
        assert offenders == ["app_ui2.py"], offenders                              # 階段 2：旗標只准 service 與 app_ui2.py（L6 opt-in 函式內唯一一個 os.environ.get 字面值）引用；其餘 production 檔一律不得
        tree = ast.parse((ROOT / "app_ui2.py").read_text(encoding="utf-8"))
        hits = [n for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value == "UI2_LOCAL_FINMIND"]
        doc_ids = {id(f.value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef)) and n.body
                   for f in n.body[:1] if isinstance(f, ast.Expr) and isinstance(f.value, ast.Constant)}
        code_hits = [n for n in hits if id(n) not in doc_ids]
        assert len(code_hits) == 1                                                 # 非 docstring 的字面值恰一個（opt-in 函式內 os.environ.get 的第一個參數；形狀鎖見 test_stock_local_lookup_service.check_app_ui2_source）

    def test_basis_and_declared_literals_are_false_only(self):
        for name in ("_assemble_finmind",):
            fn = _fn(name)
            seen = {}
            for n in ast.walk(fn):
                if isinstance(n, ast.keyword) and n.arg in ("source_user_declared", "basis_verified"):
                    assert isinstance(n.value, ast.Constant) and n.value.value is False, (n.arg, ast.unparse(n.value))
                    seen[n.arg] = seen.get(n.arg, 0) + 1
            assert seen == {"source_user_declared": 2, "basis_verified": 1}        # VM＋證據兩站點＋facts 一站點
        assert "price_basis_verified=True" not in SVC_SRC and "basis_verified=True" not in SVC_SRC

    def test_finmind_functions_have_no_cache_write_global_or_decorator(self):
        banned_calls = {"print", "open", "exec", "eval", "__import__", "input", "setattr"}
        banned_attrs = {"write_text", "write_bytes", "to_parquet", "to_csv", "to_pickle", "unlink", "mkdir", "makedirs", "write",
                        "cache_data", "cache_resource", "session_state", "setdefault", "update", "pop", "clear"}
        for name in FINMIND_FUNCS:
            fn = _fn(name)
            assert not fn.decorator_list, name
            assert not [n for n in ast.walk(fn) if isinstance(n, (ast.Global, ast.Nonlocal))], name
            for n in ast.walk(fn):
                if isinstance(n, ast.Call):
                    f = n.func
                    if isinstance(f, ast.Name):
                        assert f.id not in banned_calls, (name, f.id)
                    if isinstance(f, ast.Attribute):
                        assert f.attr not in banned_attrs, (name, f.attr)

    def test_module_level_has_no_new_mutable_state_for_finmind(self):
        for n in SVC_TREE.body:
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and ("FINMIND" in t.id) for t in n.targets):
                assert isinstance(n.value, (ast.Constant, ast.Name)), ast.unparse(n)

    def test_no_second_authority_helpers_and_public_surface_is_unchanged(self):
        tops = [n.name for n in SVC_TREE.body if isinstance(n, ast.FunctionDef)]
        for dup in ("_check_proof", "_hosted", "_is_loopback", "_resolve_roots"):
            assert tops.count(dup) == 1, dup                                       # 沒有第二套隔離 helper
        public = sorted(n.name for n in SVC_TREE.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                        and not n.name.startswith("_"))
        assert public == ["run_local_lookup", "run_local_lookup_with_evidence", "run_local_lookup_with_research_evidence"]
        assert not (ROOT / "src" / "services" / "stock_finmind_local_lookup_service.py").exists()   # 不留 A 的獨立 L3 檔（無孤立 caller）

    def test_notes_are_replaced_before_any_exit_that_returns_a_vm_with_data(self):
        fn = _fn("_assemble_finmind")
        src = ast.unparse(fn)
        assert "LIMITATION_BASIS_UNVERIFIED if n == TEXT_LIMIT_UNADJUSTED" in src and "LIMITATION_FINMIND_VOLUME_UNIT" in src
        # `LocalLookupResponse(op=OP_FINMIND_QUERY, ok=True, vm=vm)` 只在 notes 替換之後建立
        replace_line = min(n.lineno for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                           and n.func.id == "replace" and any(k.arg == "notes" for k in n.keywords))
        ok_lines = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                    and n.func.id == "LocalLookupResponse"]
        assert ok_lines and all(line > replace_line for line in ok_lines)

    def test_no_production_caller_of_the_finmind_op_outside_the_service_and_contract(self):
        offenders = []
        for p in _production_py():
            if p == SVC_PATH or p.relative_to(ROOT).as_posix() == "shared/ui2_contract/local_lookup_request.py":
                continue
            t = p.read_text(encoding="utf-8", errors="ignore")
            if "OP_FINMIND_QUERY" in t or "finmind_query" in t:
                offenders.append(p.relative_to(ROOT).as_posix())
        assert offenders == ["src/ui2/views/target.py"], offenders                 # 階段 2：除 service 與 L0 契約外，只有 L5 `views/target.py`（`call_finmind` 單一呼叫點）；L6 `app_ui2.py`、其餘檔一律零引用
