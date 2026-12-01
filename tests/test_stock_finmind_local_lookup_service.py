"""tests/test_stock_finmind_local_lookup_service.py — 本機免費 FinMind 帳號查一檔（L3；R23.135 授權 A）。

對應 src/services/stock_finmind_local_lookup_service.py:run_finmind_local_lookup。
⛔ 全離線：autouse 封鎖 socket、`requests`，並在結束時斷言 0 次連線嘗試；取數一律走注入的假 `fetch`，或
「真 `fetch_stock_latest_ohlcv`＋假 `finmind_get`」。`FINMIND_TOKEN` 值是本檔自創的哨兵字串，從不真實。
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
    OP_QUERY, REASON_BAD_REQUEST, REASON_BIND_NOT_LOOPBACK, REASON_HOSTED_RUNTIME, REASON_HOST_NOT_LOOPBACK,
    REASON_NOT_ENABLED, REASON_NO_REQUEST_CONTEXT, REASON_PARSE_FAILED, REASON_PROXY_HEADERS_PRESENT,
    LocalLookupResponse, build_local_proof,
)
from shared.ui2_contract.quote_view import QuoteViewState
from shared.ui2_contract.stock_research_evidence import SOURCE_LABEL_FINMIND_STOCK_PRICE
from src.compute.strategy.stock_research_facts import LIMITATION_BASIS_UNVERIFIED
from src.data.core import finmind_client as fc
from src.data.stock import stock_latest_ohlcv as l1
from src.services import stock_finmind_local_lookup_service as svc
from src.services import stock_local_lookup_service as old_svc
from src.services.stock_finmind_local_lookup_service import (
    FINMIND_OUTCOME_CODES, FinmindLookupOutcome, run_finmind_local_lookup, run_finmind_local_lookup_detailed,
)

ROOT = Path(__file__).resolve().parent.parent
SVC_PATH = Path(svc.__file__)
TOKEN = "TOKEN-SENTINEL-b83f0a1c"
NOW = datetime(2026, 11, 27, 8, 30, tzinfo=timezone.utc)          # 台北 11-27 16:30
LAST_BAR = date(2026, 11, 26)
PROOF = build_local_proof("127.0.0.1", {"Host": "localhost:8501"})
_SVC_NAMES = ("stock_finmind_local_lookup_service", "run_finmind_local_lookup", "FinmindLookupOutcome", "FINMIND_OUTCOME_CODES")
ENV_OK = {"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": TOKEN}
KW = dict(now=NOW, os_name="posix", cwd="/home/someone", repo_root=str(ROOT))


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return f
    monkeypatch.setattr(socket.socket, "connect", _boom("connect"))
    monkeypatch.setattr(socket, "create_connection", _boom("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _boom("getaddrinfo"))
    import requests
    monkeypatch.setattr(requests.sessions.Session, "request", _boom("Session.request"))
    monkeypatch.setattr(requests, "get", _boom("requests.get"))
    yield
    assert attempts == [], f"測試期間出現連線嘗試：{attempts}"


# ───────────────────────── 合成資料與假 fetch ─────────────────────────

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
    """假 `fetch`：記錄呼叫；回傳指定結果或丟例外。"""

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
    fake = FakeFinmind(rows, failed_entries)
    monkeypatch.setattr(l1, "finmind_get", fake)
    return fake


def run(symbol="0050", proof=PROOF, **over):
    kw = dict(KW)
    kw.update(over)
    kw.setdefault("environ", dict(ENV_OK))
    return run_finmind_local_lookup(symbol, proof, **kw)


def run_d(symbol="0050", proof=PROOF, **over):
    kw = dict(KW)
    kw.update(over)
    kw.setdefault("environ", dict(ENV_OK))
    return run_finmind_local_lookup_detailed(symbol, proof, **kw)


def cell(vm, key):
    return next(c for c in (vm.ohlcv + vm.indicators) if c.key == key)


# ───────────────────────── 預設關閉與隔離（先於 token、先於網路）─────────────────────────

class TestGates:
    @pytest.mark.parametrize("flag", [None, "", "0", "true", "True", "yes", "1 ", " 1", "01", "11", "on"])
    def test_flag_must_be_exactly_one(self, flag):
        env = SpyEnv({"FINMIND_TOKEN": TOKEN, **({} if flag is None else {"UI2_LOCAL_FINMIND": flag})})
        f = RecordingFetch()
        r = run(environ=env, fetch=f)
        assert (r.ok, r.reason_code, r.vm, r.op) == (False, REASON_NOT_ENABLED, None, OP_QUERY)
        assert f.calls == [] and "FINMIND_TOKEN" not in env.reads          # 先於讀 token、先於 fetch

    @pytest.mark.parametrize("os_name", ["nt", "java", "", 5])
    def test_non_posix_not_enabled(self, os_name):
        f = RecordingFetch()
        r = run(os_name=os_name, fetch=f)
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
    def test_loopback_proof(self, proof, code):
        env = SpyEnv(ENV_OK)
        f = RecordingFetch()
        r = run(proof=proof, environ=env, fetch=f)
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
    def test_hosted_negative_evidence(self, kw, env_extra):
        env = SpyEnv({**ENV_OK, **env_extra})
        f = RecordingFetch()
        r = run(environ=env, fetch=f, **kw)
        assert r.reason_code == REASON_HOSTED_RUNTIME and f.calls == [] and "FINMIND_TOKEN" not in env.reads

    @pytest.mark.parametrize("env_extra", [{"STREAMLIT_SHARING_MODE": ""}, {"STREAMLIT_RUNTIME_ENV": ""}])
    def test_empty_hosted_marker_is_not_hosted(self, env_extra):
        f = RecordingFetch()
        run(environ={**ENV_OK, **env_extra}, fetch=f)
        assert len(f.calls) == 1

    @pytest.mark.parametrize("token", [None, "", "   ", "\t", 123, b"tok"])
    def test_missing_or_blank_token(self, token):
        env = {"UI2_LOCAL_FINMIND": "1"} if token is None else {"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": token}
        f = RecordingFetch()
        r = run(environ=env, fetch=f)
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_NOT_ENABLED, None) and f.calls == []

    @pytest.mark.parametrize("sym", ["", "   ", "abc", "50", "2330.TW", "２３３０", "23 30", "12345678", "A2330", None, 2330, b"0050"])
    def test_invalid_symbol_never_fetches(self, sym):
        f = RecordingFetch()
        r = run(symbol=sym, fetch=f)
        assert (r.ok, r.reason_code, r.vm) == (False, REASON_BAD_REQUEST, None) and f.calls == []

    @pytest.mark.parametrize("over", [
        dict(environ=["not", "a", "mapping"]), dict(now=datetime(2026, 11, 27, 8, 30)), dict(cwd=123), dict(repo_root=b"x"),
    ])
    def test_bad_injected_types_are_bad_request_not_raise(self, over):
        f = RecordingFetch()
        assert run(fetch=f, **over).reason_code == REASON_BAD_REQUEST and f.calls == []

    @pytest.mark.parametrize("proof", [None, "proof", object(), object.__new__(REQ.LocalProof)])
    def test_bad_proof_is_bad_request(self, proof):
        f = RecordingFetch()
        assert run(proof=proof, fetch=f).reason_code == REASON_BAD_REQUEST and f.calls == []

    def test_check_order_flag_before_proof_before_hosted_before_symbol_before_token(self):
        bad = build_local_proof("0.0.0.0", None)
        f = RecordingFetch()
        # flag 關 + 壞 proof → not_enabled（先判旗標）
        assert run(proof=bad, environ={"FINMIND_TOKEN": TOKEN}, fetch=f).reason_code == REASON_NOT_ENABLED
        # flag 開 + 壞 proof + 缺 token → proof 原因（先於 token）
        assert run(proof=bad, environ={"UI2_LOCAL_FINMIND": "1"}, fetch=f).reason_code == REASON_BIND_NOT_LOOPBACK
        # 託管 + 壞代號 → hosted（先於代號）
        assert run(symbol="x", cwd="/mount/src/a", fetch=f).reason_code == REASON_HOSTED_RUNTIME
        # 壞代號 + 缺 token → bad_request（代號先於 token）
        assert run(symbol="x", environ={"UI2_LOCAL_FINMIND": "1"}, fetch=f).reason_code == REASON_BAD_REQUEST
        assert f.calls == []

    def test_default_environ_is_real_environment_flag_off(self, monkeypatch):
        monkeypatch.delenv("UI2_LOCAL_FINMIND", raising=False)
        monkeypatch.setenv("FINMIND_TOKEN", TOKEN)
        f = RecordingFetch()
        r = run_finmind_local_lookup("0050", PROOF, now=NOW, os_name="posix", cwd="/home/x", repo_root=str(ROOT), fetch=f)
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    def test_token_only_from_injected_environ_not_files_or_secrets(self, monkeypatch, tmp_path):
        monkeypatch.setenv("FINMIND_TOKEN", "REAL-ENV-TOKEN-MUST-NOT-LEAK")     # 真環境有值，但注入的 environ 沒有
        f = RecordingFetch()
        r = run(environ={"UI2_LOCAL_FINMIND": "1"}, fetch=f)
        assert r.reason_code == REASON_NOT_ENABLED and f.calls == []

    def test_does_not_raise_on_garbage(self):
        for sym in (None, 1, [], {}, "x" * 10_000):
            run(symbol=sym, fetch=RecordingFetch())


class TestIsolationHelpersParity:
    """重述的隔離 helper 與既有服務的私有版本對拍（防漂移）。"""

    PROOFS = [PROOF, build_local_proof("0.0.0.0", {"Host": "localhost"}), build_local_proof(None, None),
              build_local_proof("127.0.0.1", {"Host": "x.example"}), build_local_proof("::1", {"Host": "[::1]"}),
              build_local_proof("localhost", {"Host": "localhost", "Via": "1"}),
              build_local_proof("127.0.0.1", {"Host": "localhost", "X-Forwarded-Proto": "https"})]

    @pytest.mark.parametrize("i", range(7))
    def test_check_proof_parity(self, i):
        assert svc._check_proof(self.PROOFS[i]) == old_svc._check_proof(self.PROOFS[i])

    @pytest.mark.parametrize("cwd", ["/home/a", "/mount/src", "/mount/src/x", "/MOUNT/src", "/mount", ""])
    @pytest.mark.parametrize("env", [{}, {"STREAMLIT_SHARING_MODE": "1"}, {"STREAMLIT_RUNTIME_ENV": ""},
                                     {"STREAMLIT_RUNTIME_ENV": "x"}, {"OTHER": "1"}])
    @pytest.mark.parametrize("roots", [None, (Path("/a"), Path("/b")), (Path("/mount/src/r"), Path("/b")),
                                       (Path("/a"), Path("/mount/src/c"))])
    def test_hosted_parity(self, cwd, env, roots):
        assert svc._hosted(env, cwd, roots) == old_svc._hosted(env, cwd, roots)

    def test_restated_constants_equal_the_old_service_values(self):
        assert svc.LOOPBACK_ADDRESSES == old_svc.LOOPBACK_ADDRESSES
        assert svc.HOSTED_ENV_MARKERS == old_svc.HOSTED_ENV_MARKERS and svc.HOSTED_CWD_PREFIXES == old_svc.HOSTED_CWD_PREFIXES
        assert svc.SUPPORTED_OS_NAME == old_svc.SUPPORTED_OS_NAME


# ───────────────────────── 呼叫 fetch 的契約 ─────────────────────────

class TestFetchContract:
    def test_arguments(self):
        f = RecordingFetch()
        run(symbol=" 0050 ", fetch=f)
        (args, kwargs), = f.calls
        assert args == ("0050",) and isinstance(args[0], str)
        assert kwargs["strict"] is True and kwargs["token"] == TOKEN
        assert kwargs["lookback_days"] == svc.LOOKUP_LOOKBACK_DAYS == 400
        assert kwargs["timeout"] == svc.LOOKUP_TIMEOUT_SECONDS <= fc.STRICT_MAX_TIMEOUT_SECONDS
        assert kwargs["now"] == NOW and kwargs["today"] == date(2026, 11, 27)

    def test_today_is_taipei_day(self):
        f = RecordingFetch()
        run(now=datetime(2026, 11, 27, 17, 0, tzinfo=timezone.utc), fetch=f)
        assert f.calls[0][1]["today"] == date(2026, 11, 28)

    def test_token_is_stripped(self):
        f = RecordingFetch()
        run(environ={**ENV_OK, "FINMIND_TOKEN": f"  {TOKEN}\n"}, fetch=f)
        assert f.calls[0][1]["token"] == TOKEN

    def test_single_call_even_on_failure_no_retry_no_fallback(self, monkeypatch):
        fake = real_fetch_with(monkeypatch, failed_entries=[fc.FINMIND_STRICT_TRANSIENT])
        r = run()                                     # 預設 fetch ＝ 真 fetch_stock_latest_ohlcv
        assert r.reason_code == REASON_PARSE_FAILED and len(fake.calls) == 1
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
        assert r.ok is True and r.reason_code is None and r.op == OP_QUERY and r.filenames == ()
        vm = r.vm
        assert vm.has_data and vm.state is QuoteViewState.OK and vm.symbol == "0050"
        assert vm.as_of_text == "資料日 2026-11-26"
        assert vm.fetched_at_text == "抓取時間 2026-11-27T08:30:00+00:00"        # 抓取時間 ≠ 資料日，且來自 L1 結果
        assert vm.source_text == f"來源 {SOURCE_LABEL_FINMIND_STOCK_PRICE}"        # 沒有「使用者自述」尾綴
        assert "使用者自述" not in vm.source_text
        assert vm.close_text == "100.20"                                             # 合成：100 + 0.1*2
        assert [cell(vm, k).value_text for k in ("open", "high", "low", "close", "volume")][:4] == \
            ["100.00", "101.20", "99.20", "100.20"]
        assert vm.research_text == "🤖 研究解釋：尚未啟用 ⬜"                          # 研究解釋仍關閉（證據區是另一塊）

    def test_no_user_declared_wording_anywhere(self, monkeypatch):
        vm = self._ok(monkeypatch, 3).vm
        text = repr(vm)
        assert "由使用者聲明" not in text and "使用者自述" not in text
        assert LIMITATION_BASIS_UNVERIFIED in vm.notes and "日K非即時" in vm.notes
        ev = vm.research_evidence
        assert ev is not None and "由使用者聲明" not in repr(ev)

    def test_evidence_object_flags(self, monkeypatch):
        captured = {}
        orig = svc.build_stock_research_evidence

        def spy(facts, **kw):
            ev = orig(facts, **kw)
            captured.update(ev=ev, kw=kw, facts=facts)
            return ev
        monkeypatch.setattr(svc, "build_stock_research_evidence", spy)
        self._ok(monkeypatch, 3)
        ev, facts, kw = captured["ev"], captured["facts"], captured["kw"]
        assert kw["source_label"] == SOURCE_LABEL_FINMIND_STOCK_PRICE and kw["source_user_declared"] is False
        assert kw["symbol"] == "0050" and kw["fetched_at"] == NOW and kw["staleness_days"] == 1
        assert ev.source_user_declared is False and ev.price_basis_verified is False and ev.price_basis == "unverified"
        assert ev.source_label == SOURCE_LABEL_FINMIND_STOCK_PRICE
        assert ev.fetched_at == NOW and ev.symbol == "0050" and ev.as_of == "2026-11-26"
        assert facts.price_basis_verified is False and facts.price_basis == "unverified"

    def test_vm_and_evidence_agree_on_source_declared_false(self, monkeypatch):
        vm = self._ok(monkeypatch, 3).vm
        assert vm.source_text == vm.research_evidence.source_text                    # 同一個來源字串
        assert "使用者自述" not in vm.research_evidence.source_text

    def test_evidence_fetched_at_text(self, monkeypatch):
        vm = self._ok(monkeypatch, 3).vm
        assert vm.research_evidence.fetched_at_text == "抓取時間 2026-11-27T08:30:00+00:00" == vm.fetched_at_text

    def test_one_bar_indicators_missing_not_zero(self, monkeypatch):
        vm = self._ok(monkeypatch, 1).vm
        assert vm.has_data and vm.close_text == "100.00"
        for k in ("ma20", "ma240", "bias20", "vol_ratio5"):
            c = cell(vm, k)
            assert c.is_missing and c.value_text == "⬜ 資料未備", k
        assert any("根數不足" in s for s in vm.research_evidence.limitations)         # 證據層原因碼 insufficient_bars 的固定句

    def test_21_bars_ma20_and_bias_present_ma240_missing(self, monkeypatch):
        rows = synth_rows(21)
        real_fetch_with(monkeypatch, rows)
        vm = run().vm
        closes = [r["close"] for r in rows]
        ma20 = sum(closes[-20:]) / 20                                                # 獨立重算（不呼叫被測程式）
        assert not cell(vm, "ma20").is_missing and cell(vm, "ma20").value_text == f"{ma20:,.2f}"
        bias = (closes[-1] / ma20 - 1) * 100
        assert not cell(vm, "bias20").is_missing and cell(vm, "bias20").value_text.lstrip("+").startswith(f"{bias:.1f}"[:3])
        assert cell(vm, "ma240").is_missing

    def test_240_bars_ma240_present(self, monkeypatch):
        rows = synth_rows(240)
        real_fetch_with(monkeypatch, rows)
        vm = run().vm
        closes = [r["close"] for r in rows]
        assert cell(vm, "ma240").value_text == f"{sum(closes[-240:]) / 240:,.2f}"
        assert not cell(vm, "ma20").is_missing and not cell(vm, "vol_ratio5").is_missing

    def test_stale_state(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))
        r = run(now=datetime(2026, 12, 20, 8, 30, tzinfo=timezone.utc))
        assert r.ok and r.vm.state is QuoteViewState.STALE and r.vm.has_data
        assert "資料正常" not in r.vm.chip_text

    def test_fresh_state_chip(self, monkeypatch):
        r = self._ok(monkeypatch, 3)
        assert r.vm.state is QuoteViewState.OK and r.vm.chip_text == "資料正常"

    def test_evidence_failure_keeps_price_volume(self, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError("evidence-boom-sentinel")
        monkeypatch.setattr(svc, "build_stock_research_evidence", boom)
        r = self._ok(monkeypatch, 3)
        assert r.ok and r.vm.has_data and r.vm.research_evidence is None
        assert "evidence-boom-sentinel" not in repr(r)
        assert LIMITATION_BASIS_UNVERIFIED in r.vm.notes and "由使用者聲明" not in repr(r.vm)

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


# ───────────────────────── 失敗顯示可區分、且不洩漏 ─────────────────────────

class TestFailureMapping:
    def _shape(self, r):
        return (r.ok, r.reason_code, None if r.vm is None else (r.vm.state, r.vm.has_data, r.vm.chip_text, r.vm.notice_text))

    def test_no_data(self, monkeypatch):
        real_fetch_with(monkeypatch, None)
        r = run()
        assert self._shape(r) == (False, REASON_PARSE_FAILED, (QuoteViewState.MISSING, False, r.vm.chip_text, r.vm.notice_text))
        assert r.vm.close_text is None and r.vm.ohlcv == () and r.vm.indicators == ()

    def test_transient_fetch_failure(self, monkeypatch):
        real_fetch_with(monkeypatch, None, [fc.FINMIND_STRICT_TRANSIENT])
        r = run()
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED and not r.vm.has_data
        assert "稍後再試" in r.vm.notice_text

    @pytest.mark.parametrize("entry", [fc.FINMIND_STRICT_REJECTED, fc.FINMIND_STRICT_REFUSED])
    def test_rejected_and_refused_are_gray_missing_not_retry_advice_not_not_enabled(self, monkeypatch, entry):
        real_fetch_with(monkeypatch, None, [entry])
        r = run()
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED)                  # 不再是 not_enabled
        assert r.vm.state is QuoteViewState.MISSING and not r.vm.has_data
        assert "稍後再試" not in repr(r.vm) and "資料未備" in r.vm.chip_text

    def test_invalid_data_is_gray_missing_not_fetch_failed(self, monkeypatch):
        rows = synth_rows(3)
        rows[1]["close"] = None
        real_fetch_with(monkeypatch, rows)
        r = run()
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.MISSING and r.vm.close_text is None
        assert "稍後再試" not in repr(r.vm)

    def test_outcomes_are_distinguishable_by_code_and_by_vm_where_l0_allows(self, monkeypatch):
        got = {}
        for name, rows, failed in (("no_data", None, ()), ("transient", None, [fc.FINMIND_STRICT_TRANSIENT]),
                                   ("rejected", None, [fc.FINMIND_STRICT_REJECTED]),
                                   ("refused", None, [fc.FINMIND_STRICT_REFUSED]), ("ok", synth_rows(3), ())):
            real_fetch_with(monkeypatch, rows, failed)
            o = run_d()
            got[name] = (o.code, o.response.reason_code, None if o.response.vm is None else o.response.vm.state)
        assert len({v[0] for v in got.values()}) == 5                                # code 兩兩不同
        # response 單獨：重試無益的三種（無資料／被拒／送出前拒絕）與 ok、transient 可分；彼此相同是 L0 詞彙限制，靠 code 區分
        assert got["no_data"][1:] == got["rejected"][1:] == got["refused"][1:] == (REASON_PARSE_FAILED, QuoteViewState.MISSING)
        assert got["transient"][1:] == (REASON_PARSE_FAILED, QuoteViewState.FETCH_FAILED)
        assert got["ok"][1:] == (None, QuoteViewState.OK)

    def test_no_data_does_not_claim_delisted_or_zero(self, monkeypatch):
        real_fetch_with(monkeypatch, None)
        vm = run().vm
        assert "下市" not in repr(vm) and "查無此股" not in repr(vm)
        assert vm.close_text is None

    def test_fetch_raises_is_fetch_failed_without_text(self):
        f = RecordingFetch(exc=RuntimeError(f"boom {TOKEN} REMOTE-TEXT"))
        r = run(fetch=f)
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED
        assert TOKEN not in repr(r) and "REMOTE-TEXT" not in repr(r) and "boom" not in repr(r)
        assert run_d(fetch=f).code == "fetch_error"

    @pytest.mark.parametrize("junk", [None, "ok", 5, {"state": "ok"}, object()])
    def test_non_result_from_fetch_is_fetch_failed(self, junk):
        r = run(fetch=RecordingFetch(junk))
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED

    def test_ok_result_with_other_symbol_is_rejected(self, monkeypatch):
        fake = FakeFinmind(synth_rows(3, sid="0050"))
        monkeypatch.setattr(l1, "finmind_get", fake)
        ok = l1.fetch_stock_latest_ohlcv("0050", token=TOKEN, today=date(2026, 11, 27), now=NOW)
        r = run(symbol="2330", fetch=RecordingFetch(ok))
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED and not r.vm.has_data

    def test_ok_result_with_other_source_is_rejected(self, monkeypatch):
        fake = FakeFinmind(synth_rows(3))
        monkeypatch.setattr(l1, "finmind_get", fake)
        ok = l1.fetch_stock_latest_ohlcv("0050", token=TOKEN, today=date(2026, 11, 27), now=NOW)
        r = run(fetch=RecordingFetch(dataclasses.replace(ok, source="Yahoo:^TWII")))      # 來源與證據標籤不一致：fail closed
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED and not r.vm.has_data

    def test_invalid_symbol_from_l1_is_bad_request(self):
        res = l1._empty(l1.STATE_INVALID_SYMBOL, None, NOW, True, l1.ERR_INVALID_SYMBOL)
        assert run(fetch=RecordingFetch(res)).reason_code == REASON_BAD_REQUEST

    def test_unknown_state_fails_closed(self):
        res = dataclasses.replace(l1._empty(l1.STATE_NO_DATA, "0050", NOW, True, None), state="weird_state")
        r = run(fetch=RecordingFetch(res))
        assert r.reason_code == REASON_PARSE_FAILED and r.vm.state is QuoteViewState.FETCH_FAILED

    def test_assembly_failure_is_missing_invalid_data_not_ok(self, monkeypatch):
        real_fetch_with(monkeypatch, synth_rows(3))

        def boom(*a, **k):
            raise ValueError("assembly-sentinel")
        monkeypatch.setattr(svc, "build_stock_research_facts", boom)
        r = run()
        assert (r.ok, r.reason_code) == (False, REASON_PARSE_FAILED) and r.vm.state is QuoteViewState.MISSING
        assert "assembly-sentinel" not in repr(r) and run_d().code == "invalid_data"

    def test_close_out_of_display_range_not_ok(self, monkeypatch):
        rows = synth_rows(3)
        for r_ in rows:
            r_.update(open=2_000_000.0, max=2_000_001.0, min=1_999_999.0, close=2_000_000.0)
        real_fetch_with(monkeypatch, rows)
        r = run()
        assert not r.ok and r.reason_code == REASON_PARSE_FAILED and not r.vm.has_data
        assert run_d().code == "invalid_data"

    @pytest.mark.parametrize("scenario", ["ok", "no_data", "transient", "rejected", "refused", "invalid", "raises"])
    def test_token_never_in_any_returned_surface(self, monkeypatch, scenario):
        fetch = None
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
        else:
            fetch = RecordingFetch(exc=RuntimeError(TOKEN))
        o = run_d(fetch=fetch)
        r = o.response
        for surface in (repr(r), str(r), repr(r.vm), str(r.vm), repr(dataclasses.asdict(r)), repr(o), o.code):
            assert TOKEN not in surface

    def test_no_print_no_log(self, monkeypatch, capsys, caplog):
        caplog.set_level("DEBUG")
        for rows, failed in ((synth_rows(3), ()), (None, ()), (None, [fc.FINMIND_STRICT_REJECTED])):
            real_fetch_with(monkeypatch, rows, failed)
            run()
        out = capsys.readouterr()
        assert out.out == "" and out.err == "" and TOKEN not in caplog.text


# ───────────────────────── 結果碼（R23.136 黃1／黃2）─────────────────────────

class TestOutcomeCodes:
    EXPECTED = ("ok", "disabled", "proof_failed", "hosted", "credential_missing", "bad_symbol", "bad_request",
                "no_data", "rejected", "refused", "transient", "invalid_data", "fetch_error")

    def test_code_set_is_closed_ascii_and_exact(self):
        assert FINMIND_OUTCOME_CODES == self.EXPECTED and isinstance(FINMIND_OUTCOME_CODES, tuple)
        assert len(set(FINMIND_OUTCOME_CODES)) == len(FINMIND_OUTCOME_CODES)
        assert all(c.isascii() and c.replace("_", "").islower() for c in FINMIND_OUTCOME_CODES)

    def test_outcome_rejects_unknown_code_and_inconsistent_ok(self):
        ok_resp = LocalLookupResponse(op=OP_QUERY, ok=False, reason_code=REASON_NOT_ENABLED)
        for bad in ("", "weird", "OK", None, 3):
            with pytest.raises((ValueError, TypeError)):
                FinmindLookupOutcome(ok_resp, bad)
        with pytest.raises(ValueError):
            FinmindLookupOutcome(ok_resp, "ok")                       # code=ok 但 response.ok=False
        with pytest.raises(TypeError):
            FinmindLookupOutcome("x", "disabled")
        assert dataclasses.is_dataclass(FinmindLookupOutcome) and FinmindLookupOutcome.__dataclass_params__.frozen

    def _case(self, name, monkeypatch, runner=None):
        run_d = runner or globals()["run_d"]
        """name → (outcome, 期望 reason_code, 期望 vm 態 或 None)。"""
        M, F = QuoteViewState.MISSING, QuoteViewState.FETCH_FAILED
        if name == "ok":
            real_fetch_with(monkeypatch, synth_rows(3)); return run_d(), None, QuoteViewState.OK
        if name == "disabled":
            return run_d(environ={"FINMIND_TOKEN": TOKEN}), REASON_NOT_ENABLED, None
        if name == "disabled_nonposix":
            return run_d(os_name="nt"), REASON_NOT_ENABLED, None
        if name == "proof_failed":
            return run_d(proof=build_local_proof("0.0.0.0", {"Host": "localhost"})), REASON_BIND_NOT_LOOPBACK, None
        if name == "hosted":
            return run_d(cwd="/mount/src/app"), REASON_HOSTED_RUNTIME, None
        if name == "credential_missing":
            return run_d(environ={"UI2_LOCAL_FINMIND": "1"}), REASON_NOT_ENABLED, None
        if name == "bad_symbol":
            return run_d(symbol="x"), REASON_BAD_REQUEST, None
        if name == "bad_request":
            return run_d(environ=["x"]), REASON_BAD_REQUEST, None
        if name == "no_data":
            real_fetch_with(monkeypatch, None); return run_d(), REASON_PARSE_FAILED, M
        if name == "rejected":
            real_fetch_with(monkeypatch, None, [fc.FINMIND_STRICT_REJECTED]); return run_d(), REASON_PARSE_FAILED, M
        if name == "refused":
            real_fetch_with(monkeypatch, None, [fc.FINMIND_STRICT_REFUSED]); return run_d(), REASON_PARSE_FAILED, M
        if name == "transient":
            real_fetch_with(monkeypatch, None, [fc.FINMIND_STRICT_TRANSIENT]); return run_d(), REASON_PARSE_FAILED, F
        if name == "invalid_data":
            rows = synth_rows(3); rows[0]["open"] = None
            real_fetch_with(monkeypatch, rows); return run_d(), REASON_PARSE_FAILED, M
        if name == "fetch_error":
            return run_d(fetch=RecordingFetch(exc=RuntimeError("x"))), REASON_PARSE_FAILED, F
        raise AssertionError(name)

    @pytest.mark.parametrize("name", EXPECTED + ("disabled_nonposix",))
    def test_every_code_positive_case(self, monkeypatch, name):
        o, reason, state = self._case(name, monkeypatch)
        code = "disabled" if name == "disabled_nonposix" else name
        assert isinstance(o, FinmindLookupOutcome) and o.code == code and code in FINMIND_OUTCOME_CODES
        assert o.response.reason_code == reason and o.response.ok is (code == "ok") and o.response.op == OP_QUERY
        if state is None:
            assert o.response.vm is None
        else:
            assert o.response.vm.state is state

    def test_credential_missing_is_not_disabled(self, monkeypatch):
        a, b = run_d(environ={"UI2_LOCAL_FINMIND": "1"}), run_d(environ={"FINMIND_TOKEN": TOKEN})
        assert a.code == "credential_missing" and b.code == "disabled" and a.code != b.code
        assert a.response == b.response                                          # L0 詞彙限制：response 層相同（not_enabled、vm=None）
        for blank in ("", "   ", "\t"):
            assert run_d(environ={"UI2_LOCAL_FINMIND": "1", "FINMIND_TOKEN": blank}).code == "credential_missing"
        assert run_d(os_name="nt", environ={"UI2_LOCAL_FINMIND": "1"}).code == "disabled"        # 先判平台，不是缺憑證

    @pytest.mark.parametrize("name", ["no_data", "rejected", "refused", "invalid_data"])
    def test_retry_useless_outcomes_are_gray_missing_without_retry_wording(self, monkeypatch, name):
        o, _, _ = self._case(name, monkeypatch)
        vm = o.response.vm
        assert vm.state is QuoteViewState.MISSING and vm.chip_text == "資料未備" and vm.notice_text == "資料未備（非 0）"
        assert "稍後再試" not in repr(vm) and "讀取失敗" not in repr(vm) and not vm.has_data and vm.close_text is None

    @pytest.mark.parametrize("name", ["transient", "fetch_error"])
    def test_transient_and_fetch_error_are_red_with_retry_wording(self, monkeypatch, name):
        o, _, _ = self._case(name, monkeypatch)
        vm = o.response.vm
        assert vm.state is QuoteViewState.FETCH_FAILED and "稍後再試" in vm.notice_text and vm.chip_text == "讀取失敗"

    @pytest.mark.parametrize("name", EXPECTED)
    def test_no_leak_and_no_misleading_wording(self, monkeypatch, name):
        o, _, _ = self._case(name, monkeypatch)
        text = repr(o) + str(o) + repr(o.response.vm)
        for bad in (TOKEN, "REMOTE", "Traceback", "https://", "api.finmindtrade", "查無", "停牌", "無成交", "無交易", "下市"):
            assert bad not in text, (name, bad)

    @pytest.mark.parametrize("name", EXPECTED)
    def test_wrapper_equals_detailed_response_bit_for_bit(self, monkeypatch, name):
        o, _, _ = self._case(name, monkeypatch)                                   # detailed
        w, _, _ = self._case(name, monkeypatch, runner=run)                       # 既有 wrapper：直接回 LocalLookupResponse
        assert type(w) is LocalLookupResponse and w == o.response and repr(w) == repr(o.response)

    def test_wrapper_delegates_to_detailed(self, monkeypatch):
        seen = []
        real = svc.run_finmind_local_lookup_detailed

        def spy(*a, **k):
            seen.append(1)
            return real(*a, **k)
        monkeypatch.setattr(svc, "run_finmind_local_lookup_detailed", spy)
        run(fetch=RecordingFetch())
        assert seen == [1]

    def test_fetch_called_at_most_once_in_detailed(self):
        f = RecordingFetch(exc=RuntimeError("x"))
        run_d(fetch=f)
        assert len(f.calls) == 1


# ───────────────────────── 靜態守衛 ─────────────────────────

class TestStatic:
    SRC = SVC_PATH.read_text(encoding="utf-8")
    TREE = ast.parse(SRC)

    def _imports(self):
        out = []
        for n in ast.walk(self.TREE):
            if isinstance(n, ast.Import):
                out += [(a.name, None) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                out += [(n.module, a.name) for a in n.names]
        return out

    def test_import_whitelist_exact(self):
        assert sorted(set(self._imports())) == sorted({
            ("__future__", "annotations"), ("os", None), ("collections.abc", "Mapping"), ("dataclasses", "dataclass"), ("dataclasses", "replace"),
            ("datetime", "date"), ("datetime", "datetime"), ("datetime", "timedelta"), ("datetime", "timezone"),
            ("pathlib", "Path"),
            ("shared.staleness", "STALE_DAYS_DAILY"),
            ("shared.staleness", "staleness_days"),
            ("shared.ui2_contract.local_lookup_request", "OP_QUERY"),
            ("shared.ui2_contract.local_lookup_request", "REASON_BAD_REQUEST"),
            ("shared.ui2_contract.local_lookup_request", "REASON_BIND_NOT_LOOPBACK"),
            ("shared.ui2_contract.local_lookup_request", "REASON_HOSTED_RUNTIME"),
            ("shared.ui2_contract.local_lookup_request", "REASON_HOST_NOT_LOOPBACK"),
            ("shared.ui2_contract.local_lookup_request", "REASON_NOT_ENABLED"),
            ("shared.ui2_contract.local_lookup_request", "REASON_NO_REQUEST_CONTEXT"),
            ("shared.ui2_contract.local_lookup_request", "REASON_PARSE_FAILED"),
            ("shared.ui2_contract.local_lookup_request", "REASON_PROXY_HEADERS_PRESENT"),
            ("shared.ui2_contract.local_lookup_request", "LocalLookupResponse"),
            ("shared.ui2_contract.local_lookup_request", "LocalProof"),
            ("shared.ui2_contract.local_lookup_result", "TEXT_LIMIT_UNADJUSTED"),
            ("shared.ui2_contract.local_lookup_result", "build_local_lookup_result"),
            ("shared.ui2_contract.local_lookup_result", "with_research_evidence"),
            ("shared.ui2_contract.quote_view", "VALUE_BEARING"),
            ("shared.ui2_contract.quote_view", "build_quote_view"),
            ("shared.ui2_contract.stock_research_evidence", "SOURCE_LABEL_FINMIND_STOCK_PRICE"),
            ("shared.ui2_contract.target_selection", "SelectionStatus"),
            ("shared.ui2_contract.target_selection", "parse_ticker_input"),
            ("src.compute.strategy.stock_research_facts", "BASIS_SOURCE_UNVERIFIED"),
            ("src.compute.strategy.stock_research_facts", "LIMITATION_BASIS_UNVERIFIED"),
            ("src.compute.strategy.stock_research_facts", "build_stock_research_facts"),
            ("src.data.stock.stock_latest_ohlcv", "DEFAULT_LOOKBACK_DAYS"),
            ("src.data.stock.stock_latest_ohlcv", "ERR_FETCH_EXCEPTION"),
            ("src.data.stock.stock_latest_ohlcv", "ERR_FETCH_REFUSED"),
            ("src.data.stock.stock_latest_ohlcv", "ERR_FETCH_REJECTED"),
            ("src.data.stock.stock_latest_ohlcv", "ERR_FETCH_TRANSIENT"),
            ("src.data.stock.stock_latest_ohlcv", "STATE_FETCH_FAILED"),
            ("src.data.stock.stock_latest_ohlcv", "STATE_INVALID_DATA"),
            ("src.data.stock.stock_latest_ohlcv", "STATE_INVALID_SYMBOL"),
            ("src.data.stock.stock_latest_ohlcv", "STATE_NO_DATA"),
            ("src.data.stock.stock_latest_ohlcv", "STATE_OK"),
            ("src.data.stock.stock_latest_ohlcv", "TAIPEI_UTC_OFFSET_HOURS"),
            ("src.data.stock.stock_latest_ohlcv", "StockLatestOhlcv"),
            ("src.data.stock.stock_latest_ohlcv", "fetch_stock_latest_ohlcv"),
            ("src.data.stock.stock_latest_ohlcv", "rows_to_bars_frame"),
            ("src.services.stock_research_evidence_adapter", "build_stock_research_evidence"),
        })

    def test_no_private_symbol_imported_from_other_modules(self):
        assert [i for i in self._imports() if i[1] and i[1].startswith("_")] == []

    def test_forbidden_top_level_modules(self):
        tops = {m.split(".")[0] for m, _ in self._imports() if m}
        assert not tops & {"streamlit", "requests", "yfinance", "socket", "logging", "threading", "urllib", "subprocess",
                           "pickle", "sqlite3", "shelve", "tempfile"}
        mods = {m for m, _ in self._imports() if m}
        assert not [m for m in mods if m.startswith(("src.ui", "src.ui2", "src.data.core.data_loader", "src.data.proxy",
                                                       "src.data.macro", "src.data.core.finmind_client"))]
        assert "proxy_helper" not in self.SRC and "_fm_raw_headers" not in self.SRC
        # 不 import 既有本機日K檔服務（該服務有「零 production 引用」守衛），也不碰來源 adapter（另有守衛）
        assert "stock_local_lookup_service" not in self.SRC and "stock_research_source_adapter" not in self.SRC
        assert "UI2_LOCAL_OHLCV_DIR" not in self.SRC

    def test_forbidden_names(self):
        names = {n.id for n in ast.walk(self.TREE) if isinstance(n, ast.Name)} | \
                {n.attr for n in ast.walk(self.TREE) if isinstance(n, ast.Attribute)}
        bare = {n.id for n in ast.walk(self.TREE) if isinstance(n, ast.Name)}
        assert not bare & {"print", "open"}                       # 內建 print／open（`latest.open` 是欄位屬性，不算）
        for banned in ("logging", "Thread", "cache_data", "cache_resource", "session_state", "secrets",
                       "to_parquet", "to_csv", "to_pickle", "write_text", "write_bytes", "fillna", "ffill", "bfill",
                       "urlopen", "getenv", "putenv", "yf", "Ticker", "download"):
            assert banned not in names, banned

    def test_environ_is_only_read_never_written(self):
        for n in ast.walk(self.TREE):
            if isinstance(n, (ast.Assign, ast.AugAssign, ast.Delete)):
                targets = n.targets if isinstance(n, (ast.Assign, ast.Delete)) else [n.target]
                for t in targets:
                    assert "environ" not in ast.unparse(t) or isinstance(t, ast.Name), ast.unparse(t)
        calls = {n.func.attr for n in ast.walk(self.TREE) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        assert not calls & {"setdefault", "update", "pop", "popitem", "clear", "putenv"}

    def test_no_global_mutable_state(self):
        for n in self.TREE.body:
            assert not isinstance(n, ast.Global)
            if isinstance(n, ast.Assign):
                assert not isinstance(n.value, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)), \
                    ast.unparse(n)
        assert not [n for n in ast.walk(self.TREE) if isinstance(n, ast.Global)]
        assert not [n for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef) and any(
            ast.unparse(d) in ("lru_cache", "cache", "functools.lru_cache", "functools.cache") for d in n.decorator_list)]

    def test_fetch_call_has_strict_true_keyword(self):
        fn = next(n for n in ast.walk(self.TREE) if isinstance(n, ast.FunctionDef) and n.name == "run_finmind_local_lookup_detailed")
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "fetcher"]
        assert len(calls) == 1
        assert {k.arg: ast.unparse(k.value) for k in calls[0].keywords}["strict"] == "True"

    def test_exactly_two_public_entry_points(self):
        pub_funcs = sorted(n.name for n in self.TREE.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                           and not n.name.startswith("_"))
        assert pub_funcs == ["run_finmind_local_lookup", "run_finmind_local_lookup_detailed"]
        pub_classes = [n.name for n in self.TREE.body if isinstance(n, ast.ClassDef)]
        assert pub_classes == ["FinmindLookupOutcome"]
        wrapper = next(n for n in self.TREE.body if isinstance(n, ast.FunctionDef) and n.name == "run_finmind_local_lookup")
        rets = [n for n in ast.walk(wrapper) if isinstance(n, ast.Return)]
        assert len(rets) == 1 and ast.unparse(rets[0].value).endswith(".response")
        assert "run_finmind_local_lookup_detailed(" in ast.unparse(rets[0].value)

    def test_flag_and_token_names(self):
        assert (svc.ENV_LOCAL_FINMIND, svc.ENABLED_VALUE, svc.ENV_FINMIND_TOKEN) == ("UI2_LOCAL_FINMIND", "1", "FINMIND_TOKEN")

    def test_source_user_declared_false_everywhere(self):
        for n in ast.walk(self.TREE):
            if isinstance(n, ast.keyword) and n.arg == "source_user_declared":
                assert ast.unparse(n.value) == "False"
            if isinstance(n, ast.keyword) and n.arg == "basis_verified":
                assert ast.unparse(n.value) == "False"

    def test_no_production_caller_anywhere(self):
        """零 production caller（含 `run_finmind_local_lookup_detailed`、`FinmindLookupOutcome`；後兩者名稱含前綴字串，同被偵測）：app.py／app_ui2.py／src/ui2/**／src/ui/**／其餘 src／shared／scripts 都不得引用本服務。"""
        offenders = []
        for base in ("src", "shared", "scripts"):
            for p in (ROOT / base).rglob("*.py"):
                if p == SVC_PATH:
                    continue
                t = p.read_text(encoding="utf-8", errors="ignore")
                if any(n in t for n in _SVC_NAMES):
                    offenders.append(p.relative_to(ROOT).as_posix())
        for p in ROOT.glob("*.py"):
            t = p.read_text(encoding="utf-8", errors="ignore")
            if any(n in t for n in _SVC_NAMES):
                offenders.append(p.name)
        assert offenders == []

    def test_ui2_layer_does_not_mention_the_new_service_or_the_flag(self):
        for p in [ROOT / "app_ui2.py", *(ROOT / "src" / "ui2").rglob("*.py")]:
            t = p.read_text(encoding="utf-8")
            assert not any(n in t for n in _SVC_NAMES) and "UI2_LOCAL_FINMIND" not in t, p.name
