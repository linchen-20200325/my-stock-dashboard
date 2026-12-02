"""tests/test_official_market_day_service.py — `src/services/official_market_day_service.py`（R23.162 O-1a 的 L3 薄服務；正式 caller 恰此一檔）。

⚠️ 所有回應主體都是**合成，不是官方回應**；⛔ 全離線：autouse fixture 封鎖 socket／requests／L1 真 transport（任何真連網嘗試＝測試紅）。
取數**一律走注入的假 transport**。涵蓋：閘門（旗標／loopback／非託管；每個條件各自拒絕；與既有本機查詢服務的 parity）、事件式單次與 memo、
連按、**跨 session**（行程內共用）、**併發單飛**、**台北日期換日**（⛔ UTC 日期）、失敗冷卻、403／429 不重試不降級、取到但內容不可用的冷卻、
顯示範圍、逾期、單日（無成交量／金額）、缺值不補 0。
"""
from __future__ import annotations

import json
import socket
import threading
import time
from datetime import date, datetime, timedelta, timezone

import pytest
import requests

import src.services.official_market_day_service as svc
from shared.fail_cooldown import FailCooldown
from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract import official_market_day as MD
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.models import FieldState, JudgementState
from src.data.stock import twse_openapi_client as client
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK

TPE = timezone(timedelta(hours=8))
#: 台北 2026-12-02 22:00（週三；UTC 14:00）。合成「現在」。
NOW = datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc)
AS_OF_ROW = "1151201"                                      # 民國 115/12/01 ＝ 2026-12-01（週二；合成）
FLAG = MD.ENV_FLAG_OFFICIAL_MARKET_DAY
ENV_OK = {FLAG: "1"}
KW = dict(os_name="posix", cwd="/tmp/o1a-fake-cwd", repo_root="/tmp/o1a-fake-repo")
VOLUME_MARK = "987654321"                                  # 成交量的唯一標記：不得出現在任何輸出


def proof(**kw):
    base = dict(bind_address="127.0.0.1", headers_present=True, request_host="127.0.0.1", proxy_header_names=())
    base.update(kw)
    return LocalProof(**base)


def req(op="read", **kw):
    return MD.MarketDayRequest(op=op, proof=proof(**kw))


def row(d=AS_OF_ROW, taiex="21000.50", chg="-123.45", vol=VOLUME_MARK, val="55555555555", tx="1234567"):
    return {"Date": d, "TradeVolume": vol, "TradeValue": val, "Transaction": tx, "TAIEX": taiex, "Change": chg}


def body(rows) -> bytes:
    return json.dumps(rows).encode("utf-8")


class FakeResp:
    def __init__(self, status=200, chunks=None, content_type="application/json; charset=utf-8"):
        chunks = [body([row()])] if chunks is None else chunks
        self.status_code = status
        self.headers = {"Content-Type": content_type, "Content-Length": str(sum(len(c) for c in chunks))}
        self._chunks = chunks
        self.closed = 0

    def iter_content(self, chunk_size=1):
        yield from self._chunks

    def close(self):
        self.closed += 1


class Transport:
    """假 transport：依序回傳 responses（或拋例外）；記錄每次呼叫（含 URL）。可選 `delay`（秒；測併發單飛）。"""

    def __init__(self, *responses, delay=0.0):
        self.responses = list(responses) or [FakeResp()]
        self.calls: list[str] = []
        self.delay = delay
        self._lock = threading.Lock()

    def __call__(self, url, *, headers, timeout):
        with self._lock:
            self.calls.append(url)
            n = len(self.calls)
        if self.delay:
            time.sleep(self.delay)
        r = self.responses[min(n - 1, len(self.responses) - 1)]
        if isinstance(r, BaseException):
            raise r
        return r


@pytest.fixture(autouse=True)
def _isolated_and_offline(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖：本測試檔限離線")
        return f
    for obj, attr in ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket, "create_connection"), (socket, "getaddrinfo"),
                      (requests.sessions.Session, "request"), (client, "_default_transport")):
        monkeypatch.setattr(obj, attr, _boom(f"{getattr(obj, '__name__', obj)}.{attr}"))
    monkeypatch.setattr(svc, "_DEFAULT_STATE", svc.MarketDayState(fetch_cooldown=FailCooldown(seconds=180.0, max_seconds=1800.0)))
    client._DEFAULT_COOLDOWN.clear()
    yield
    client._DEFAULT_COOLDOWN.clear()
    assert attempts == [], f"測試期間出現真連網嘗試：{attempts}"


def fresh_state():
    return svc.MarketDayState(fetch_cooldown=FailCooldown(seconds=180.0, max_seconds=1800.0))


def read(transport=None, *, state=None, now=NOW, environ=None, request=None, **kw):
    args = dict(KW)
    args.update(kw)
    return svc.run_official_market_day(request if request is not None else req("read"), environ=ENV_OK if environ is None else environ,
                                       now=now, transport=transport, state=state, **args)


# ═════════════════════ 1. 閘門（旗標／loopback／非託管／型別）═════════════════════
class TestGates:
    def test_open_gate_probe_makes_no_network_and_no_memo(self):
        t, st = Transport(), fresh_state()
        r = read(t, state=st, request=req("probe"))
        assert r.ok and r.op == "probe" and r.vm is None and r.reason_code is None
        assert t.calls == [] and st.memo == {}

    @pytest.mark.parametrize("env", [{}, {FLAG: ""}, {FLAG: "0"}, {FLAG: "true"}, {FLAG: " 1"}, {FLAG: "1 "}, {FLAG: "TRUE"}, {FLAG: "yes"},
                                     {"UI2_LOCAL_FINMIND": "1"}, {"UI2_LOCAL_OHLCV_DIR": "/tmp/x"}, {"FINMIND_TOKEN": "t"}])
    @pytest.mark.parametrize("op", ["probe", "read"])
    def test_flag_must_be_exactly_1(self, env, op):
        t = Transport()
        r = read(t, environ=env, request=req(op))
        assert not r.ok and r.reason_code == MD.REASON_NOT_ENABLED and r.vm is None
        assert t.calls == []

    @pytest.mark.parametrize("name", ["posix"])
    def test_posix_only(self, name):
        assert read(Transport(), os_name="nt", request=req("probe")).reason_code == MD.REASON_NOT_ENABLED
        assert read(Transport(), os_name="java", request=req("read")).reason_code == MD.REASON_NOT_ENABLED
        assert read(Transport(), os_name=None, request=req("probe")).ok in (True, False)      # 真平台由環境決定；此處只證明不 raise
        assert read(Transport(), os_name=1, request=req("probe")).reason_code == MD.REASON_NOT_ENABLED

    @pytest.mark.parametrize("kw,code", [
        ({"bind_address": None}, MD.REASON_BIND_NOT_LOOPBACK), ({"bind_address": "0.0.0.0"}, MD.REASON_BIND_NOT_LOOPBACK),
        ({"bind_address": ""}, MD.REASON_BIND_NOT_LOOPBACK), ({"bind_address": "192.168.1.5"}, MD.REASON_BIND_NOT_LOOPBACK),
        ({"headers_present": False, "request_host": None}, MD.REASON_NO_REQUEST_CONTEXT),
        ({"request_host": None}, MD.REASON_HOST_NOT_LOOPBACK), ({"request_host": "example.com"}, MD.REASON_HOST_NOT_LOOPBACK),
        ({"request_host": "my-app.streamlit.app"}, MD.REASON_HOST_NOT_LOOPBACK),
        ({"proxy_header_names": ("x-forwarded-for",)}, MD.REASON_PROXY_HEADERS_PRESENT),
        ({"proxy_header_names": ("forwarded", "x-forwarded-host")}, MD.REASON_PROXY_HEADERS_PRESENT),
    ])
    @pytest.mark.parametrize("op", ["probe", "read"])
    def test_loopback_proof_each_condition_rejects_on_its_own(self, kw, code, op):
        t = Transport()
        r = read(t, request=req(op, **kw))
        assert not r.ok and r.reason_code == code and t.calls == []

    @pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
    def test_each_loopback_spelling_is_accepted(self, host):
        assert read(Transport(), request=req("probe", bind_address=host, request_host=host)).ok

    @pytest.mark.parametrize("op", ["probe", "read"])
    @pytest.mark.parametrize("kw", [{"cwd": "/mount/src/app"}, {"cwd": "/mount/src"}, {"repo_root": "/mount/src/my-repo"}])
    def test_hosted_paths_reject(self, kw, op):
        t = Transport()
        r = read(t, request=req(op), **kw)
        assert not r.ok and r.reason_code == MD.REASON_HOSTED_RUNTIME and t.calls == []

    @pytest.mark.parametrize("marker", ["STREAMLIT_SHARING_MODE", "STREAMLIT_RUNTIME_ENV"])
    @pytest.mark.parametrize("op", ["probe", "read"])
    def test_hosted_env_markers_reject_only_when_non_empty(self, marker, op):
        t = Transport()
        r = read(t, environ={**ENV_OK, marker: "streamlit-cloud"}, request=req(op))
        assert not r.ok and r.reason_code == MD.REASON_HOSTED_RUNTIME and t.calls == []
        assert read(Transport(), environ={**ENV_OK, marker: ""}, request=req(op)).ok

    def test_gate_order_flag_before_proof_before_hosted(self):
        assert read(Transport(), environ={}, request=req("read", bind_address=None), cwd="/mount/src").reason_code == MD.REASON_NOT_ENABLED
        assert read(Transport(), request=req("read", bind_address=None), cwd="/mount/src").reason_code == MD.REASON_BIND_NOT_LOOPBACK

    def test_non_request_raises_and_bad_injections_are_bad_request_before_any_network(self):
        with pytest.raises(TypeError):
            svc.run_official_market_day({"op": "read"})                                      # type: ignore[arg-type]
        t = Transport()
        for kw in ({"environ": [("k", "v")]}, {"now": datetime(2026, 12, 2, 14, 0)}, {"cwd": 123}, {"repo_root": b"x"}, {"state": object()}):
            args = dict(KW)
            args.update(kw)
            args.setdefault("environ", ENV_OK)
            args.setdefault("now", NOW)
            r = svc.run_official_market_day(req("read"), transport=t, **args)
            assert not r.ok and r.reason_code == MD.REASON_BAD_REQUEST, kw
        assert t.calls == []

    def test_bad_proof_object_is_bad_request_not_raise(self):
        r = req("read")
        object.__setattr__(r, "proof", object())
        assert read(Transport(), request=r).reason_code == MD.REASON_BAD_REQUEST

    def test_every_call_revalidates_the_gate(self):
        t, st = Transport(), fresh_state()
        assert read(t, state=st).ok and len(t.calls) == 1
        # memo 已有成功結果，但閘門一旦不成立，**不得**回 memo（無快取）
        r = read(t, state=st, request=req("read", bind_address="0.0.0.0"))
        assert not r.ok and r.reason_code == MD.REASON_BIND_NOT_LOOPBACK
        r = read(t, state=st, environ={})
        assert not r.ok and r.reason_code == MD.REASON_NOT_ENABLED
        assert len(t.calls) == 1


def _valid_proof_combos():
    out = []
    for bind in ("127.0.0.1", "localhost", "::1", None, "", "0.0.0.0", "::", "127.0.0.2", "LOCALHOST", "::1:8501"):
        for present in (True, False):
            for host in ("127.0.0.1", "localhost", "::1", None, "example.com", "my-app.streamlit.app"):
                for proxies in ((), ("x-forwarded-for",)):
                    try:
                        LocalProof(bind_address=bind, headers_present=present, request_host=host, proxy_header_names=proxies)
                    except (ValueError, TypeError):
                        continue                                                    # L0 本身不接受的組合（不是閘門的事）
                    out.append((bind, present, host, proxies))
    return out


_VALID_PROOF_COMBOS = _valid_proof_combos()


class TestGateParityWithTheExistingLocalLookupService:
    """本檔的閘門是**自帶的一份**（不 import 舊服務的私有閘門）；以 parity 測試釘住兩邊常數與逐案判定相同。"""

    def test_constants_are_equal(self):
        import src.services.stock_local_lookup_service as old
        assert svc.LOOPBACK_ADDRESSES == old.LOOPBACK_ADDRESSES
        assert svc.HOSTED_CWD_PREFIXES == old.HOSTED_CWD_PREFIXES
        assert svc.HOSTED_ENV_MARKERS == old.HOSTED_ENV_MARKERS
        assert svc.SUPPORTED_OS_NAME == old.SUPPORTED_OS_NAME
        assert svc.TAIPEI_UTC_OFFSET_HOURS == old.TAIPEI_UTC_OFFSET_HOURS

    def test_new_module_does_not_import_the_old_services_private_gates(self):
        import ast
        from pathlib import Path
        tree = ast.parse(Path(svc.__file__).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                assert "stock_local_lookup_service" not in (n.module or "")
            if isinstance(n, ast.Import):
                assert all("stock_local_lookup_service" not in a.name for a in n.names)

    @pytest.mark.parametrize("combo", _VALID_PROOF_COMBOS)
    def test_check_proof_matches_old(self, combo):
        import src.services.stock_local_lookup_service as old
        p = LocalProof(bind_address=combo[0], headers_present=combo[1], request_host=combo[2], proxy_header_names=combo[3])
        assert svc._check_proof(p) == old._check_proof(p)

    def test_the_parity_grid_is_not_vacuous(self):
        assert len(_VALID_PROOF_COMBOS) >= 100
        import src.services.stock_local_lookup_service as old
        outcomes = {old._check_proof(LocalProof(bind_address=c[0], headers_present=c[1], request_host=c[2], proxy_header_names=c[3]))
                    for c in _VALID_PROOF_COMBOS}
        assert len(outcomes) >= 4                                                  # 四種拒絕碼＋通過都有被覆蓋

    @pytest.mark.parametrize("cwd", ["/tmp/x", "/mount/src", "/mount/src/a", "/mount/srcx", "/home/u/mount/src", ""])
    @pytest.mark.parametrize("repo", ["/tmp/r", "/mount/src/r", "/home/u/repo"])
    @pytest.mark.parametrize("env", [{}, {"STREAMLIT_SHARING_MODE": "x"}, {"STREAMLIT_RUNTIME_ENV": ""}, {"STREAMLIT_RUNTIME_ENV": "cloud"}])
    def test_hosted_matches_old(self, cwd, repo, env):
        import src.services.stock_local_lookup_service as old
        assert svc._hosted(env, cwd, svc._resolve_roots(repo, cwd)) == old._hosted(env, cwd, old._resolve_roots(repo, cwd))
        assert svc._hosted(env, cwd, None) == old._hosted(env, cwd, None)


# ═════════════════════ 2. 讀取結果（四態＋逾期＋單日）═════════════════════
class TestReadResults:
    def test_success_values_dates_and_credit(self):
        t = Transport()
        r = read(t)
        assert r.ok and r.op == "read" and r.reason_code is None
        vm = r.vm
        assert vm.state is FieldState.OK
        assert vm.close_text == "21,000.50" and vm.change_text == "-123.45"
        assert vm.as_of == "2026-12-01"
        assert vm.fetched_at_text == "抓取時間 2026-12-02 22:00（台北時間）"                      # UTC 14:00 → 台北 22:00（抓取時間，不是發布時間）
        assert vm.source_text == MD.source_credit("2026-12-01")
        assert t.calls == [client.URL_FMTQIK]                                                     # 只打 FMTQIK 一個端點

    def test_only_fmtqik_is_ever_requested_never_the_ohlc_endpoint(self):
        t, st = Transport(), fresh_state()
        read(t, state=st)
        read(t, state=st, now=NOW + timedelta(days=1))
        assert set(t.calls) == {client.URL_FMTQIK}
        assert all("MI_5MINS" not in u and "indicesReport" not in u for u in t.calls)

    @pytest.mark.parametrize("chg,expected", [("-123.45", "-123.45"), ("+99.5", "99.50"), ("99.5", "99.50"), ("0", "0.00"), ("-0.01", "-0.01"),
                                              ("1234.5", "1,234.50")])
    def test_change_is_the_official_value_not_computed(self, chg, expected):
        r = read(Transport(FakeResp(chunks=[body([row(chg=chg)])])))
        assert r.vm.change_text == expected

    def test_change_is_never_derived_from_two_rows(self):
        rows = [row("1151130", taiex="20250.10", chg="5.00"), row("1151201", taiex="21234.56", chg="7.00")]     # 兩列相減會是 984.46
        r = read(Transport(FakeResp(chunks=[body(rows)])))
        assert r.vm.close_text == "21,234.56" and r.vm.change_text == "7.00" and r.vm.as_of == "2026-12-01"
        assert "984.46" not in repr(r.vm) and "20,250.10" not in repr(r.vm)

    def test_only_the_last_dated_row_is_shown_no_trend_no_history(self):
        rows = [row("1151126", taiex="19000.00"), row("1151127", taiex="19500.00"), row("1151130", taiex="20000.00"), row("1151201", taiex="21000.50")]
        r = read(Transport(FakeResp(chunks=[body(rows)])))
        text = repr(r)
        assert r.vm.as_of == "2026-12-01"
        for earlier in ("19,000.00", "19,500.00", "20,000.00", "2026-11-26", "2026-11-27", "2026-11-30"):
            assert earlier not in text

    def test_volume_value_and_transactions_never_reach_the_output(self):
        r = read(Transport())
        text = repr(r) + repr(r.vm)
        for mark in (VOLUME_MARK, "55555555555", "1234567", "55,555,555,555", "987,654,321"):
            assert mark not in text
        import dataclasses
        assert not any(w in f.name for f in dataclasses.fields(r.vm) for w in ("volume", "trade", "transaction", "amount"))

    def test_stale_value_is_still_shown_with_the_existing_stale_marker(self):
        later = NOW + timedelta(days=12)                                                          # 資料日距今 > 7 天
        r = read(Transport(), now=later)
        expected = staleness_days(date(2026, 12, 1), today=later.astimezone(TPE).date())
        assert expected > STALE_DAYS_DAILY
        assert r.vm.state is FieldState.STALE and r.vm.stale_days == expected
        assert r.vm.close_text == "21,000.50" and r.vm.status_text == f"⚠ 過期 {expected} 天"

    def test_exactly_at_the_threshold_is_not_stale(self):
        for delta in range(0, 10):
            now = NOW + timedelta(days=delta)
            r = read(Transport(), now=now, state=fresh_state())
            d = staleness_days(date(2026, 12, 1), today=now.astimezone(TPE).date())
            assert (r.vm.state is FieldState.STALE) == (d > STALE_DAYS_DAILY), (delta, d)

    def test_empty_array_is_missing_with_no_number_and_never_zero(self):
        vm = read(Transport(FakeResp(chunks=[b"[]"]))).vm
        assert vm.state is FieldState.MISSING and vm.status_text == "⬜ 資料未備"
        assert (vm.close_text, vm.change_text, vm.as_of) == (None, None, None)

    @pytest.mark.parametrize("raw", [b"not json", b"{}", b'[{"Date":"1151201"}]', b'[1,2]', b'[{"Date":"1151201","TradeVolume":"1","TradeValue":"1","Transaction":"1","TAIEX":"--","Change":"1"}]',
                                     b'[{"Date":"1151201","TradeVolume":"0","TradeValue":"1","Transaction":"1","TAIEX":"1","Change":"1"}]',
                                     ])
    def test_garbage_is_undeterminable_never_a_number(self, raw):
        vm = read(Transport(FakeResp(chunks=[raw]))).vm
        assert vm.state is JudgementState.UNDETERMINABLE and vm.status_text == "⬜ 無法判定"
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text) == (None,) * 5

    def test_a_row_dated_after_taipei_today_is_undeterminable(self):
        vm = read(Transport(FakeResp(chunks=[body([row(d="1151203")])]))).vm                      # 台北本日 12-02；12-03 為未來
        assert vm.state is JudgementState.UNDETERMINABLE

    def test_close_outside_the_display_range_is_undeterminable_and_cooled_down(self):
        t, st = Transport(FakeResp(chunks=[body([row(taiex="2000000.00")])])), fresh_state()
        assert read(t, state=st).vm.state is JudgementState.UNDETERMINABLE
        assert read(t, state=st).vm.state is JudgementState.UNDETERMINABLE
        assert len(t.calls) == 1 and st.memo == {}                                                 # 範圍外不入 memo；冷卻內不重打

    @pytest.mark.parametrize("status", [429, 500, 503, 403, 404, 301, 302])
    def test_http_failure_is_unavailable_red_state_with_no_number(self, status):
        vm = read(Transport(FakeResp(status=status))).vm
        assert vm.state is FieldState.UNAVAILABLE and vm.status_text == "讀取失敗" and vm.close_text is None

    def test_transport_exception_is_unavailable(self):
        vm = read(Transport(TimeoutError("boom-marker-1"))).vm
        assert vm.state is FieldState.UNAVAILABLE
        assert "boom-marker-1" not in repr(vm)

    def test_non_json_content_type_is_unavailable(self):
        assert read(Transport(FakeResp(content_type="text/html"))).vm.state is FieldState.UNAVAILABLE


# ═════════════════════ 3. 限頻：memo／連按／跨 session／併發／換日／冷卻 ═════════════════════
class TestRateLimitDesign:
    def test_repeated_clicks_in_one_run_hit_upstream_once(self):
        t, st = Transport(), fresh_state()
        results = [read(t, state=st) for _ in range(6)]
        assert len(t.calls) == 1
        assert all(r.vm == results[0].vm for r in results)

    def test_memo_returns_the_original_fetched_at_not_the_new_clock(self):
        t, st = Transport(), fresh_state()
        first = read(t, state=st, now=NOW)
        second = read(t, state=st, now=NOW + timedelta(hours=1))
        assert second.vm.fetched_at_text == first.vm.fetched_at_text == "抓取時間 2026-12-02 22:00（台北時間）"

    def test_two_independent_sessions_share_the_process_memo(self):
        """Streamlit 的兩個 session 是同一個行程裡的兩條執行緒；沒有 `state` 注入＝行程內預設狀態。"""
        t = Transport()
        a = read(t)                                  # session A
        b = read(t)                                  # session B（沒有任何 session 資料可共用，只有行程記憶體）
        assert len(t.calls) == 1 and a.vm == b.vm

    def test_default_state_is_module_level_and_in_memory_only(self):
        assert isinstance(svc._DEFAULT_STATE, svc.MarketDayState)
        import inspect
        src = inspect.getsource(svc)
        for banned in ("open(", "to_parquet", "write_text", "json.dump", "pickle", "sqlite", "st.session_state", "streamlit"):
            assert banned not in src.split('"""', 2)[2], banned                                    # 檔頭 docstring 之後的程式碼

    def test_concurrent_clicks_across_threads_make_exactly_one_upstream_call(self):
        t, st = Transport(delay=0.15), fresh_state()
        out: list = [None] * 12
        errors: list = []
        gate = threading.Barrier(12)

        def work(i):
            try:
                gate.wait(timeout=5)
                out[i] = read(t, state=st)
            except BaseException as e:                                                              # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=work, args=(i,)) for i in range(12)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=20)
        assert errors == []
        assert len(t.calls) == 1, t.calls
        assert all(r is not None and r.ok and r.vm == out[0].vm for r in out)

    def test_concurrent_failure_also_makes_one_upstream_call(self):
        t, st = Transport(FakeResp(status=503), delay=0.1), fresh_state()
        out: list = [None] * 8
        gate = threading.Barrier(8)

        def work(i):
            gate.wait(timeout=5)
            out[i] = read(t, state=st)
        threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
        [th.start() for th in threads]
        [th.join(timeout=20) for th in threads]
        assert len(t.calls) == 1
        assert all(r.vm.state is FieldState.UNAVAILABLE for r in out)

    def test_taipei_date_rollover_invalidates_the_memo(self):
        t, st = Transport(), fresh_state()
        before = datetime(2026, 12, 2, 15, 59, tzinfo=timezone.utc)        # 台北 12-02 23:59
        after = datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)          # 台北 12-03 00:00（UTC 日期仍是 12-02）
        read(t, state=st, now=before)
        read(t, state=st, now=before + timedelta(seconds=30))
        assert len(t.calls) == 1
        read(t, state=st, now=after)
        assert len(t.calls) == 2                                           # 新台北日期＝新鍵
        assert [k[1] for k in st.memo] == ["2026-12-03"]                    # 舊日期的 memo 已清除（有界）

    def test_the_key_is_the_taipei_date_never_the_utc_date(self):
        t, st = Transport(), fresh_state()
        a = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)              # 台北 12-02 18:00
        b = datetime(2026, 12, 2, 17, 0, tzinfo=timezone.utc)              # 台北 12-03 01:00（UTC 同一天）
        read(t, state=st, now=a)
        read(t, state=st, now=b)
        assert len(t.calls) == 2                                           # UTC 日期相同但台北日期不同＝兩次
        t2, st2 = Transport(), fresh_state()
        c = datetime(2026, 12, 2, 17, 0, tzinfo=timezone.utc)              # 台北 12-03 01:00
        d = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)              # 台北 12-03 18:00（UTC 日期不同）
        read(t2, state=st2, now=c)
        read(t2, state=st2, now=d)
        assert len(t2.calls) == 1                                          # UTC 日期不同但台北日期相同＝一次

    def test_taipei_today_helper(self):
        assert svc.taipei_today(datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)) == date(2026, 12, 3)
        assert svc.taipei_today(datetime(2026, 12, 2, 15, 59, tzinfo=timezone.utc)) == date(2026, 12, 2)
        assert svc.taipei_today(datetime(2026, 12, 3, 0, 0, tzinfo=TPE)) == date(2026, 12, 3)

    def test_failure_is_not_memoized_and_cooled_down(self):
        t, st = Transport(FakeResp(status=503), FakeResp()), fresh_state()
        a = read(t, state=st)
        assert a.vm.state is FieldState.UNAVAILABLE and st.memo == {}
        b = read(t, state=st)                                                # 冷卻期內：不重打、仍是失敗
        assert b.vm.state is FieldState.UNAVAILABLE and len(t.calls) == 1
        st.fetch_cooldown.clear()                                            # 冷卻過後
        c = read(t, state=st)
        assert c.vm.state is FieldState.OK and len(t.calls) == 2 and len(st.memo) == 1
        d = read(t, state=st)                                                # 成功後 memo
        assert d.vm == c.vm and len(t.calls) == 2

    @pytest.mark.parametrize("status", [403, 429])
    def test_403_and_429_are_not_retried_and_not_downgraded(self, status):
        t, st = Transport(FakeResp(status=status)), fresh_state()
        for _ in range(5):
            assert read(t, state=st).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1                                             # 一次、沒有重試、沒有第二個 URL（不降級直連／不走中繼）
        assert set(t.calls) == {client.URL_FMTQIK}
        assert st.memo == {}

    def test_tls_and_environment_strictness_come_from_l1_and_the_caller_cannot_bypass_it(self):
        """L1 的 `_new_session`／`_default_transport` 設定（verify／trust_env／不跟轉址）不變；本檔不傳任何 transport 以外的覆寫。"""
        import inspect
        sess = client._new_session()
        try:
            assert sess.verify is True and sess.trust_env is False and sess.proxies == {}
        finally:
            sess.close()
        src = inspect.getsource(svc)
        for banned in ("verify=", "proxies=", "allow_redirects", "trust_env", "requests.", "Session(", "urllib", "http.client"):
            assert banned not in src, banned

    def test_unusable_content_is_cooled_down_but_not_memoized(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), FakeResp()), fresh_state()
        assert read(t, state=st).vm.state is FieldState.MISSING
        assert read(t, state=st).vm.state is FieldState.MISSING              # 冷卻內：不重打
        assert len(t.calls) == 1 and st.memo == {}
        st.content_cooldown.clear()                                          # 冷卻過後（例如官方稍後才發布）
        assert read(t, state=st).vm.state is FieldState.OK and len(t.calls) == 2

    def test_success_clears_the_content_cooldown_key(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), FakeResp()), fresh_state()
        read(t, state=st)
        st.content_cooldown.clear()
        read(t, state=st)
        assert len(st.content_cooldown) == 0 and len(st.memo) == 1

    def test_probe_never_touches_the_network_or_the_memo_even_when_memo_is_warm(self):
        t, st = Transport(), fresh_state()
        read(t, state=st)
        n = len(t.calls)
        for _ in range(3):
            assert read(t, state=st, request=req("probe")).vm is None
        assert len(t.calls) == n

    def test_contract_violation_from_l1_is_unavailable_not_success(self, monkeypatch):
        monkeypatch.setattr(svc, "result_from_fetch", lambda fetch, today: (_ for _ in ()).throw(ValueError("x")))
        vm = read(Transport()).vm
        assert vm.state is FieldState.UNAVAILABLE


class TestTheCallerIsTheOnlyThinEntry:
    def test_public_surface(self):
        public = {n for n in dir(svc) if not n.startswith("_") and callable(getattr(svc, n)) and getattr(getattr(svc, n), "__module__", "") == svc.__name__}
        assert public == {"MarketDayState", "run_official_market_day", "taipei_today"}

    def test_default_transport_is_the_real_one_only_when_none_is_injected(self, monkeypatch):
        calls = []

        def fake_real(url, *, headers, timeout):
            calls.append(url)
            return FakeResp()
        monkeypatch.setattr(client, "_default_transport", fake_real)
        assert read(None).vm.state is FieldState.OK                           # transport=None → L1 預設 transport（此處以 monkeypatch 取代）
        assert calls == [client.URL_FMTQIK]

    def test_endpoint_constant_is_fmtqik(self):
        assert ENDPOINT_FMTQIK == "fmtqik"
