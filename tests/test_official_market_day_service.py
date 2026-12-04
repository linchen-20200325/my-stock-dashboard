"""tests/test_official_market_day_service.py — `src/services/official_market_day_service.py`（R23.162 O-1a 的 L3 薄服務；正式 caller 恰此一檔）。

⚠️ 所有回應主體都是**合成，不是官方回應**；⛔ 全離線：autouse fixture 封鎖 socket／requests／L1 真 transport（任何真連網嘗試＝測試紅）。
取數**一律走假 transport**——注入點是 **L1 模組級的 `_default_transport`**（本檔 `fetch_endpoint(ENDPOINT_FMTQIK)` 不接受任何 transport／時鐘／冷卻參數，R23.169 4）。涵蓋：閘門（旗標／loopback／非託管；每個條件各自拒絕；與既有本機查詢服務的 parity）、事件式單次與 memo、
連按、**跨 session**（行程內共用）、**併發單飛**、**台北日期換日**（⛔ UTC 日期）、失敗冷卻、403／429 不重試不降級、取到但內容不可用的冷卻、
顯示範圍、逾期、單日（無成交量／金額）、缺值不補 0。
"""
from __future__ import annotations

import json
import socket
import threading
import time
from datetime import date, datetime, timedelta, timezone, tzinfo

import pytest
import requests

import src.services.official_market_day_service as svc
from shared.fail_cooldown import FailCooldown
from shared.staleness import STALE_DAYS_DAILY, staleness_days
from shared.ui2_contract import official_market_day as MD
from shared.ui2_contract.local_lookup_request import LocalProof
from shared.ui2_contract.models import FieldState, JudgementState
from src.data.stock import twse_openapi_client as client
from src.data.stock.twse_market_day import ENDPOINT_FMTQIK, SOURCE_BY_ENDPOINT, MarketFactsRow, TwseMarketDayResult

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


def ohlc_row(d=AS_OF_ROW, o="20900.10", h="21100.00", lo="20800.00", c="21000.50"):
    """MI_5MINS_HIST 合成一列（收盤預設與 `row()` 的 TAIEX 21000.50 一致＝對帳通過）。"""
    return {"Date": d, "OpeningIndex": o, "HighestIndex": h, "LowestIndex": lo, "ClosingIndex": c}


def ohlc_resp(rows=None, **kw):
    return FakeResp(chunks=[body([ohlc_row()] if rows is None else rows)], **kw)


class Transport:
    """假 transport：以 URL 分流——FMTQIK 依序回傳 `responses`、開高低收端點依序回傳 `ohlc`（預設一列、與 `row()` 對帳通過；或拋例外）。
    `calls`＝**所有**請求的 URL（依序）；`fm_calls`／`oh_calls`＝各端點的請求。可選 `delay`（秒；測併發單飛）。
    O-1b：一次完整成功的點按＝FMTQIK 1＋開高低收 1＝`calls` 長度 2；FMTQIK 沒有可顯示收盤時不發第二個請求。"""

    def __init__(self, *responses, ohlc=None, delay=0.0):
        self.responses = list(responses) or [FakeResp()]
        self.ohlc_responses = list(ohlc) if ohlc else [ohlc_resp()]
        self.calls: list[str] = []
        self.delay = delay
        self._lock = threading.Lock()

    @property
    def fm_calls(self) -> list[str]:
        return [u for u in self.calls if u == client.URL_FMTQIK]

    @property
    def oh_calls(self) -> list[str]:
        return [u for u in self.calls if u == client.URL_MI_5MINS_HIST]

    def __call__(self, url, *, headers, timeout):
        with self._lock:
            self.calls.append(url)
            if url == client.URL_MI_5MINS_HIST:
                n, pool = len(self.oh_calls), self.ohlc_responses
            else:
                n, pool = len(self.fm_calls), self.responses
        if self.delay:
            time.sleep(self.delay)
        r = pool[min(n - 1, len(pool) - 1)]
        if isinstance(r, BaseException):
            raise r
        return r


_MP: dict = {}
_CLOCK = [NOW]


class _FixedDT(datetime):
    """替換 L1 模組內的 `datetime`：L1 蓋 `fetched_at` 時讀到固定時鐘（`read()` 會同步成與注入的 `now` 相同）。"""
    @classmethod
    def now(cls, tz=None):
        n = _CLOCK[0].astimezone(tz) if tz is not None else _CLOCK[0]
        return cls(n.year, n.month, n.day, n.hour, n.minute, n.second, n.microsecond, tzinfo=n.tzinfo)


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
    monkeypatch.setattr(svc, "_DEFAULT_STATE", svc.MarketDayState())
    monkeypatch.setattr(client, "datetime", _FixedDT)
    _CLOCK[0] = NOW
    _MP["mp"] = monkeypatch
    client._DEFAULT_COOLDOWN.clear()
    yield
    client._DEFAULT_COOLDOWN.clear()
    _MP.clear()
    assert attempts == [], f"測試期間出現真連網嘗試：{attempts}"


def install(transport) -> None:
    """把假 transport 裝在 L1 的模組級替換點（`client._default_transport`）；本檔的呼叫不帶任何 transport 參數。"""
    _MP["mp"].setattr(client, "_default_transport", transport)


def fresh_state():
    return svc.MarketDayState()


def read(transport=None, *, state=None, now=NOW, environ=None, request=None, **kw):
    args = dict(KW)
    args.update(kw)
    if transport is not None:
        install(transport)
    if now is not None:
        _CLOCK[0] = now
    return svc.run_official_market_day(request if request is not None else req("read"), environ=ENV_OK if environ is None else environ,
                                       now=now, state=state, **args)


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
            install(t)
            r = svc.run_official_market_day(req("read"), **args)
            assert not r.ok and r.reason_code == MD.REASON_BAD_REQUEST, kw
        assert t.calls == []

    def test_bad_proof_object_is_bad_request_not_raise(self):
        r = req("read")
        object.__setattr__(r, "proof", object())
        assert read(Transport(), request=r).reason_code == MD.REASON_BAD_REQUEST

    def test_every_call_revalidates_the_gate(self):
        t, st = Transport(), fresh_state()
        assert read(t, state=st).ok and len(t.calls) == 2                               # O-1b：FMTQIK 1＋開高低收 1
        # memo 已有成功結果，但閘門一旦不成立，**不得**回 memo（無快取）
        r = read(t, state=st, request=req("read", bind_address="0.0.0.0"))
        assert not r.ok and r.reason_code == MD.REASON_BIND_NOT_LOOPBACK
        r = read(t, state=st, environ={})
        assert not r.ok and r.reason_code == MD.REASON_NOT_ENABLED
        assert len(t.calls) == 2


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
        assert t.calls == [client.URL_FMTQIK, client.URL_MI_5MINS_HIST]                          # O-1b：先 FMTQIK、再開高低收；僅此兩個端點

    def test_only_the_two_approved_endpoints_are_ever_requested(self):
        t, st = Transport(), fresh_state()
        read(t, state=st)
        read(t, state=st, now=NOW + timedelta(days=1))
        assert set(t.calls) == {client.URL_FMTQIK, client.URL_MI_5MINS_HIST}
        assert len(t.fm_calls) == 2 and len(t.oh_calls) == 2                                      # 兩個台北日各一次（每端點每日至多一次）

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
        assert len(t.fm_calls) == 1 and len(t.oh_calls) == 1 and len(t.calls) == 2              # O-1b：六連按＝每端點各 1 次，GET 總數 2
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
        assert len(t.calls) == 2 and a.vm == b.vm

    def test_default_state_is_module_level_and_in_memory_only(self):
        assert isinstance(svc._DEFAULT_STATE, svc.MarketDayState)
        import inspect
        src = inspect.getsource(svc)
        for banned in ("open(", "to_parquet", "write_text", "json.dump", "pickle", "sqlite", "st.session_state", "streamlit"):
            assert banned not in src.split('"""', 2)[2], banned                                    # 檔頭 docstring 之後的程式碼

    def test_concurrent_clicks_across_threads_make_exactly_one_upstream_call(self):
        """單飛（非阻塞）：同時按的 12 條執行緒只有一條取數（GET 總數＝1）；拿不到鎖者**立刻**得到固定失敗態「讀取失敗」（不等待、不取數）。"""
        t, st = Transport(delay=0.3), fresh_state()
        install(t)
        out: list = [None] * 12
        errors: list = []
        gate = threading.Barrier(12)

        def work(i):
            try:
                gate.wait(timeout=5)
                out[i] = read(state=st)
            except BaseException as e:                                                              # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=work, args=(i,)) for i in range(12)]
        for th in threads:
            th.start()
        for th in threads:
            th.join(timeout=20)
        assert errors == []
        assert len(t.calls) == 2, t.calls                                                          # 一條執行緒取數＝FMTQIK 1＋開高低收 1
        oks = [r for r in out if r.vm.state is FieldState.OK]
        fails = [r for r in out if r.vm.state is FieldState.UNAVAILABLE]
        assert len(oks) >= 1 and len(oks) + len(fails) == 12
        assert all(r.vm == oks[0].vm for r in oks) and all(r.vm.status_text == "讀取失敗" for r in fails)

    def test_concurrent_failure_also_makes_one_upstream_call(self):
        t, st = Transport(FakeResp(status=503), delay=0.2), fresh_state()
        install(t)
        out: list = [None] * 8
        gate = threading.Barrier(8)

        def work(i):
            gate.wait(timeout=5)
            out[i] = read(state=st)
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
        assert len(t.calls) == 2
        read(t, state=st, now=after)
        assert len(t.calls) == 4                                           # 新台北日期＝新鍵（每端點各再 1 次）
        assert [k[1] for k in st.memo] == ["2026-12-03"]                    # 舊日期的 memo 已清除（有界）

    def test_the_key_is_the_taipei_date_never_the_utc_date(self):
        t, st = Transport(), fresh_state()
        a = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)              # 台北 12-02 18:00
        b = datetime(2026, 12, 2, 17, 0, tzinfo=timezone.utc)              # 台北 12-03 01:00（UTC 同一天）
        read(t, state=st, now=a)
        read(t, state=st, now=b)
        assert len(t.fm_calls) == 2 and len(t.oh_calls) == 2               # UTC 日期相同但台北日期不同＝各兩次
        t2, st2 = Transport(), fresh_state()
        c = datetime(2026, 12, 2, 17, 0, tzinfo=timezone.utc)              # 台北 12-03 01:00
        d = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)              # 台北 12-03 18:00（UTC 日期不同）
        read(t2, state=st2, now=c)
        read(t2, state=st2, now=d)
        assert len(t2.fm_calls) == 1 and len(t2.oh_calls) == 1             # UTC 日期不同但台北日期相同＝各一次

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
        client._DEFAULT_COOLDOWN.clear()                                            # 冷卻過後
        c = read(t, state=st)
        assert c.vm.state is FieldState.OK and len(t.calls) == 3 and len(st.memo) == 1
        d = read(t, state=st)                                                # 成功後 memo
        assert d.vm == c.vm and len(t.calls) == 3

    @pytest.mark.parametrize("status", [403, 429])
    def test_403_and_429_are_not_retried_and_not_downgraded(self, status):
        t, st = Transport(FakeResp(status=status)), fresh_state()
        for _ in range(5):
            assert read(t, state=st).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1                                             # 一次、沒有重試、沒有第二個 URL（不降級直連／不走中繼）
        assert set(t.calls) == {client.URL_FMTQIK}
        assert st.memo == {}

    def test_tls_and_environment_strictness_come_from_l1_and_the_caller_cannot_bypass_it(self):
        """L1 的 `_new_session`／`_default_transport` 設定（verify／trust_env／不跟轉址）不變；本檔呼叫 L1 不帶任何覆寫參數。"""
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
        assert read(t, state=st).vm.state is FieldState.OK and len(t.calls) == 3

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


# ═════════════════ 3b. 當日停止（rejected）／取鎖逾時／時鐘失敗／格式 fail closed ═════════════════
#: 本檔的限頻規則是**本專案自訂的保守規則**，不是官方限制；用語見 `TestWording`。
class TestRejectedDayStop:
    @pytest.mark.parametrize("status", [403, 429, 404, 301, 302, 400, 401])
    def test_rejected_http_status_stops_all_gets_for_the_rest_of_the_taipei_day(self, status):
        t, st = Transport(FakeResp(status=status), FakeResp()), fresh_state()
        assert read(t, state=st).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1 and st.rejected_days == {"2026-12-02"}
        client._DEFAULT_COOLDOWN.clear()                                         # 即使 L1 冷卻被清掉（等同冷卻過期）：同日仍不再發 GET
        for hours in (0, 1, 1.5):
            assert read(t, state=st, now=NOW + timedelta(hours=hours)).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1, t.calls

    def test_day_stop_follows_the_l1_error_code(self):
        """停止條件只看 L1 回的 `error_code == rejected`（本檔不自己解讀 HTTP 狀態）：以 monkeypatch 的 L1 回應驗證兩個方向。"""
        calls = []

        def fake_fetch(endpoint_id):
            calls.append(endpoint_id)
            return client.OpenApiFetch(endpoint_id=endpoint_id, ok=False, body=None, fetched_at=_FixedDT.now(timezone.utc), error_code=code["v"])
        code = {"v": client.ERR_TRANSIENT}
        st = fresh_state()
        mp = pytest.MonkeyPatch()
        try:
            mp.setattr(svc, "fetch_endpoint", fake_fetch)
            read(state=st)
            assert st.rejected_days == set() and len(calls) == 1             # transient → 不當日停止
            read(state=st)
            assert len(calls) == 2                                           # （這個假 L1 不做冷卻，所以會再打一次：證明本檔沒有自己加停止）
            code["v"] = client.ERR_REJECTED
            read(state=st)
            assert st.rejected_days == {"2026-12-02"} and len(calls) == 3
            read(state=st)
            assert len(calls) == 3                                           # rejected → 之後同日零 GET
            code["v"] = client.ERR_REFUSED
            st2 = fresh_state()
            read(state=st2)
            assert st2.rejected_days == set()                                # refused（本機拒發）不是「上游拒絕」
        finally:
            mp.undo()

    def test_rejected_day_resumes_on_the_next_taipei_day_and_never_by_utc_date(self):
        t, st = Transport(FakeResp(status=403), FakeResp()), fresh_state()
        a = datetime(2026, 12, 2, 15, 59, tzinfo=timezone.utc)               # 台北 12-02 23:59
        read(t, state=st, now=a)
        client._DEFAULT_COOLDOWN.clear()
        read(t, state=st, now=a + timedelta(seconds=30))
        assert len(t.calls) == 1
        b = datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)                # 台北 12-03 00:00（UTC 日期仍是 12-02）
        client._DEFAULT_COOLDOWN.clear()
        r = read(t, state=st, now=b)
        assert len(t.calls) == 3 and r.vm.state is FieldState.OK             # 新台北日期＝解除
        assert st.rejected_days == {"2026-12-02"}                           # 舊日期殘留一天無妨（鍵是日期；新日期不在集合內）

    def test_old_days_are_pruned_so_the_set_stays_bounded(self):
        st = fresh_state()
        for i, status in enumerate((403, 403, 403)):
            t = Transport(FakeResp(status=status))
            client._DEFAULT_COOLDOWN.clear()
            read(t, state=st, now=NOW + timedelta(days=i))
        assert st.rejected_days == {"2026-12-04"}

    @pytest.mark.parametrize("status", [500, 502, 503, 504])            # 429 自 R23.170 起歸 rejected（當日停止），見下一個測試
    def test_transient_failures_are_not_day_stopped_but_cooled_down_by_l1(self, status):
        t, st = Transport(FakeResp(status=status), FakeResp()), fresh_state()
        read(t, state=st)
        assert st.rejected_days == set()
        read(t, state=st)
        assert len(t.calls) == 1                                             # L1 冷卻內不重打
        client._DEFAULT_COOLDOWN.clear()
        assert read(t, state=st).vm.state is FieldState.OK and len(t.calls) == 3   # 冷卻過後可再試（不是當日停止）

    def test_429_stops_all_gets_for_the_rest_of_the_taipei_day(self):
        """R23.170（取代先前的 KNOWN_GAP 現況斷言）：429 與 403 一樣當日停止——L1 冷卻清除（＝冷卻過期）後，同一台北日期內**仍**零 GET。
        本檔仍不自己解讀 HTTP 碼（停止條件只看 L1 `error_code`；L1 已把 429 歸 `rejected`）。"""
        t, st = Transport(FakeResp(status=429), FakeResp()), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is FieldState.UNAVAILABLE and vm.status_text == "讀取失敗"        # 既有文案，未新增
        assert len(t.calls) == 1 and st.rejected_days == {"2026-12-02"}
        for hours in (0, 0.5, 1, 1.5, 1.99):                                  # NOW＝台北 12-02 22:00 → 23:59，皆同一台北日
            client._DEFAULT_COOLDOWN.clear()
            assert read(t, state=st, now=NOW + timedelta(hours=hours)).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1, t.calls

    @pytest.mark.parametrize("status", [429, 403])
    def test_a_rejection_at_23_59_50_does_not_stop_the_next_taipei_day_but_the_l1_cooldown_still_blocks(self, status):
        """QA Y-2（跨台北午夜）：23:59:50 被拒 → 次日 00:00:10 L1 回冷卻複本（**不清冷卻**）→ 上游 0 次、`rejected_days` **不含次日**；
        L1 冷卻過期後，次日可再試恰 1 次。（舊行為把次日也記成停止日 → 冷卻過期後次日仍被擋。）"""
        t, st = Transport(FakeResp(status=status), FakeResp()), fresh_state()
        a = datetime(2026, 12, 2, 15, 59, 50, tzinfo=timezone.utc)           # 台北 12-02 23:59:50
        assert read(t, state=st, now=a).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1 and st.rejected_days == {"2026-12-02"}
        b = datetime(2026, 12, 2, 16, 0, 10, tzinfo=timezone.utc)            # 台北 12-03 00:00:10（UTC 日期仍是 12-02）；L1 冷卻仍有效
        r = read(t, state=st, now=b)
        assert r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert len(t.calls) == 1                                             # 冷卻複本：不打上游（保守、無轟炸）
        assert "2026-12-03" not in st.rejected_days, st.rejected_days
        assert read(t, state=st, now=b + timedelta(seconds=5)).vm.state is FieldState.UNAVAILABLE and len(t.calls) == 1   # 冷卻未過：仍 0 次
        client._DEFAULT_COOLDOWN.clear()                                     # L1 冷卻過期
        ok = read(t, state=st, now=b + timedelta(minutes=10))
        assert len(t.calls) == 3 and ok.vm.state is FieldState.OK            # 次日再試恰 1 次
        assert read(t, state=st, now=b + timedelta(minutes=11)).vm.state is FieldState.OK and len(t.calls) == 3   # 之後走 memo

    def test_a_rejection_at_23_59_50_still_stops_the_rest_of_that_same_taipei_day(self):
        """對照組（Y-2 只修跨日那一格）：同一台北日（23:59:50 → 23:59:59），冷卻清除後仍 0 次。"""
        t, st = Transport(FakeResp(status=429), FakeResp()), fresh_state()
        a = datetime(2026, 12, 2, 15, 59, 50, tzinfo=timezone.utc)
        read(t, state=st, now=a)
        client._DEFAULT_COOLDOWN.clear()
        assert read(t, state=st, now=a + timedelta(seconds=9)).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1 and st.rejected_days == {"2026-12-02"}

    def test_429_day_stop_resumes_only_on_the_next_taipei_day_never_by_utc_date(self):
        t, st = Transport(FakeResp(status=429), FakeResp()), fresh_state()
        a = datetime(2026, 12, 2, 15, 59, tzinfo=timezone.utc)               # 台北 12-02 23:59
        read(t, state=st, now=a)
        client._DEFAULT_COOLDOWN.clear()
        read(t, state=st, now=a + timedelta(seconds=59))                     # 台北 12-02 23:59:59：仍停止
        assert len(t.calls) == 1
        b = datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)                # 台北 12-03 00:00（UTC 日期仍是 12-02）
        client._DEFAULT_COOLDOWN.clear()
        r = read(t, state=st, now=b)
        assert len(t.calls) == 3 and r.vm.state is FieldState.OK             # 跨台北日才可再試

    def test_exception_and_timeout_failures_are_transient_not_day_stopped(self):
        t, st = Transport(TimeoutError("x"), FakeResp()), fresh_state()
        read(t, state=st)
        assert st.rejected_days == set()
        client._DEFAULT_COOLDOWN.clear()
        assert read(t, state=st).vm.state is FieldState.OK

    def test_a_rejected_day_never_serves_a_stale_memo_as_failure_and_a_memo_wins_first(self):
        t, st = Transport(), fresh_state()
        ok = read(t, state=st)
        st.rejected_days.add("2026-12-02")                                   # 人為：同日已有成功 memo 時，memo 優先（不降成讀取失敗）
        assert read(t, state=st).vm == ok.vm and len(t.calls) == 2

    def test_failures_are_never_memoized(self):
        t, st = Transport(FakeResp(status=403)), fresh_state()
        read(t, state=st)
        assert st.memo == {}

    def test_multi_session_get_total_is_one_after_rejection(self):
        """多 session（行程內預設狀態）：第一個 session 被拒絕後，其他 session 同日 GET 總數仍為 1。"""
        t = Transport(FakeResp(status=403))
        for _ in range(5):
            assert read(t).vm.state is FieldState.UNAVAILABLE
        client._DEFAULT_COOLDOWN.clear()
        for _ in range(5):
            assert read(t).vm.state is FieldState.UNAVAILABLE
        assert len(t.calls) == 1


def _run_with_deadline(fn, seconds=3.0):
    """在工作執行緒跑 `fn`，最多等 `seconds`；回 (完成了嗎, 結果, 耗時)。⛔ 不在主執行緒直接呼叫可能阻塞的東西（變異版會卡住時，測試要紅不是掛）。"""
    box: dict = {}

    def work():
        box["r"] = fn()
    th = threading.Thread(target=work, daemon=True)
    t0 = time.monotonic()
    th.start()
    th.join(timeout=seconds)
    return (not th.is_alive()), box.get("r"), time.monotonic() - t0


class TestSingleFlightAndLockFailClosed:
    def test_click_times_n_threads_times_n_and_multi_session_total_is_one(self):
        t = Transport(delay=0.3)                                              # 行程內預設狀態＝多 session 共用
        install(t)
        out = []
        gate = threading.Barrier(10)

        def work():
            gate.wait(timeout=5)
            for _ in range(3):                                                # 每條執行緒連按 3 次
                out.append(read())
        ths = [threading.Thread(target=work) for _ in range(10)]
        [th.start() for th in ths]
        [th.join(timeout=30) for th in ths]
        assert len(out) == 30 and len(t.calls) == 2
        oks = [r for r in out if r.vm.state is FieldState.OK]
        assert oks and all(r.vm == oks[0].vm for r in oks)
        assert all(r.vm.status_text == "讀取失敗" for r in out if r.vm.state is FieldState.UNAVAILABLE)

    def test_a_holder_stuck_in_the_fetch_makes_the_second_session_fail_closed_immediately(self):
        """持鎖者卡在取數中：第二個 session **立即**得到固定失敗態（不等待、不取數、GET 總數仍為 1）。
        ⛔ 若把非阻塞取鎖改回阻塞，第二個 session 會被卡到持鎖者結束 → `_run_with_deadline` 逾時 → 本測試紅。"""
        release = threading.Event()
        entered = threading.Event()

        def stuck_transport(url, *, headers, timeout):
            entered.set()
            release.wait(timeout=15)
            return FakeResp()
        st = fresh_state()
        install(stuck_transport)
        first: dict = {}
        th = threading.Thread(target=lambda: first.setdefault("r", read(state=st)), daemon=True)
        th.start()
        try:
            assert entered.wait(timeout=5)
            done, r, elapsed = _run_with_deadline(lambda: read(state=st), seconds=2.0)
            assert done, "第二個 session 被持鎖者卡住（鎖不是非阻塞）"
            assert elapsed < 1.0
            assert r.ok and r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
            assert st.memo == {} and st.rejected_days == set()               # 不是新的失敗類別：沒有寫任何狀態
        finally:
            release.set()
            th.join(timeout=10)
        assert first["r"].vm.state is FieldState.OK
        assert read(state=st).vm.state is FieldState.OK                      # 持鎖者完成後：memo 命中（GET 總數不變）

    def test_a_stuck_holder_means_total_get_is_one(self):
        gets = []
        release = threading.Event()
        entered = threading.Event()

        def stuck(url, *, headers, timeout):
            gets.append(url)
            entered.set()
            release.wait(timeout=15)
            return FakeResp()
        st = fresh_state()
        install(stuck)
        th = threading.Thread(target=lambda: read(state=st), daemon=True)
        th.start()
        try:
            assert entered.wait(timeout=5)
            for _ in range(5):
                done, r, _ = _run_with_deadline(lambda: read(state=st), seconds=2.0)
                assert done and r.vm.state is FieldState.UNAVAILABLE
        finally:
            release.set()
            th.join(timeout=10)
        assert len(gets) == 2

    def test_the_lock_is_held_across_check_and_fetch(self):
        """持鎖者取數時，另一個 session 不會自己再打（單飛）：它拿不到鎖就立即失敗；鎖釋放後第二位讀到 memo。"""
        t, st = Transport(delay=0.4), fresh_state()
        install(t)
        seen = {}

        th = threading.Thread(target=lambda: seen.setdefault("a", read(state=st)))
        th.start()
        time.sleep(0.1)
        assert st.lock.locked()
        b = read(state=st)
        assert b.vm.state is FieldState.UNAVAILABLE                          # 取不到鎖：立即固定失敗態
        th.join(timeout=10)
        assert len(t.calls) == 2 and seen["a"].vm.state is FieldState.OK
        assert read(state=st).vm == seen["a"].vm and len(t.calls) == 2

    def test_held_lock_fails_closed_without_fetching(self):
        t = Transport()
        st = fresh_state()
        st.lock.acquire()
        try:
            done, r, elapsed = _run_with_deadline(lambda: read(t, state=st), seconds=2.0)
        finally:
            st.lock.release()
        assert done and elapsed < 1.0
        assert r.ok and r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert t.calls == []                                                  # 取不到鎖：不取數
        assert read(t, state=st).vm.state is FieldState.OK                    # 鎖釋放後恢復（沒有留下壞狀態）

    def test_failing_to_acquire_does_not_release_a_lock_it_does_not_own(self):
        st = fresh_state()
        st.lock.acquire()
        done, _, _ = _run_with_deadline(lambda: read(Transport(), state=st), seconds=2.0)
        assert done and st.lock.locked()                                      # 沒取到鎖者沒有 release 別人的鎖
        st.lock.release()

    def test_a_warm_memo_is_served_even_while_another_session_holds_the_lock(self):
        """免鎖快路徑：成功 memo 已存在時，即使有別的 session 持鎖，也直接回 memo（不被擋住、不取數）。"""
        t, st = Transport(), fresh_state()
        ok = read(t, state=st)
        st.lock.acquire()
        try:
            done, r, _ = _run_with_deadline(lambda: read(t, state=st), seconds=2.0)
        finally:
            st.lock.release()
        assert done and r.vm == ok.vm and len(t.calls) == 2

    def test_broken_lock_object_fails_closed(self):
        class BrokenLock:
            def acquire(self, *a, **k):
                raise RuntimeError("lock broken")

            def release(self):
                raise AssertionError("never acquired")
        t, st = Transport(), fresh_state()
        st.lock = BrokenLock()
        r = read(t, state=st)
        assert r.vm.state is FieldState.UNAVAILABLE and t.calls == []

    def test_lock_is_released_after_an_exception_inside(self, monkeypatch):
        st = fresh_state()
        monkeypatch.setattr(svc, "fetch_endpoint", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
        with pytest.raises(RuntimeError):
            read(Transport(), state=st)
        assert not st.lock.locked()

    def test_the_state_has_no_timeout_or_total_deadline_knob(self):
        """R23.169 2：舊的「總時限＋緩衝」逾時設計已移除（改為非阻塞）；狀態物件沒有 `lock_timeout`／`fetch_cooldown`。"""
        st = fresh_state()
        assert not hasattr(st, "lock_timeout") and not hasattr(st, "fetch_cooldown")
        assert not hasattr(svc, "LOCK_ACQUIRE_TIMEOUT_SECONDS")


class TestFromCooldownMapping:
    """R23.169 3：L1 冷卻期內回的是前一次失敗的複本（`from_cooldown=True`，沒有打上游）→ 固定失敗態；不入 memo、不寫本檔冷卻、不是新失敗。"""

    def test_cooldown_replica_is_the_fixed_failure_state_and_not_memoized(self):
        t, st = Transport(FakeResp(status=503), FakeResp()), fresh_state()
        a = read(t, state=st)
        assert a.vm.state is FieldState.UNAVAILABLE and len(t.calls) == 1
        b = read(t, state=st)                                                 # L1 冷卻內：複本
        assert b.vm.state is FieldState.UNAVAILABLE and b.vm.status_text == "讀取失敗" and len(t.calls) == 1
        assert st.memo == {} and len(st.content_cooldown) == 0

    def test_l1_never_builds_an_ok_replica(self):
        """L1 契約：`ok=True` 的結果不可能是冷卻複本（建構即拒絕）→ 本檔只需處理「失敗複本」。"""
        with pytest.raises(ValueError):
            client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=True, body=b"[]", fetched_at=_FixedDT.now(timezone.utc), error_code=None, from_cooldown=True)

    def test_the_replica_flag_is_mapped_before_the_result_converter_sees_it(self, monkeypatch):
        """映射必須在 `result_from_fetch` **之前**（該函式不看 `from_cooldown`）：即使轉換器對這份複本回了「可用」結果，也不得顯示、不得入 memo。
        （以替身轉換器模擬「複本被當成一次新的成功解析」；映射被拿掉 → 本測試紅。）"""
        rep = client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=False, body=None, fetched_at=_FixedDT.now(timezone.utc), error_code=client.ERR_TRANSIENT, from_cooldown=True)
        monkeypatch.setattr(svc, "fetch_endpoint", lambda endpoint_id: rep)
        good = client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=True, body=body([row()]), fetched_at=_FixedDT.now(timezone.utc), error_code=None)
        real_convert = svc.result_from_fetch
        monkeypatch.setattr(svc, "result_from_fetch", lambda fetch, today: real_convert(good, today=today))
        st = fresh_state()
        r = read(state=st)
        assert r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert st.memo == {} and len(st.content_cooldown) == 0

    def test_a_cooldown_replica_of_a_rejection_still_stops_the_day(self, monkeypatch):
        rej = client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=False, body=None, fetched_at=_FixedDT.now(timezone.utc), error_code=client.ERR_REJECTED, from_cooldown=True)
        monkeypatch.setattr(svc, "fetch_endpoint", lambda endpoint_id: rej)
        st = fresh_state()
        read(state=st)
        assert st.rejected_days == {"2026-12-02"}

    def test_a_cooldown_replica_of_a_rejection_from_the_previous_taipei_day_does_not_stop_today(self, monkeypatch):
        """QA Y-2：冷卻複本保留原失敗時間（前一台北日）→ 日鍵取該 `fetched_at`，**不**把今天記成停止日；本次仍不打上游、回讀取失敗。"""
        at = _FixedDT(2026, 12, 1, 15, 59, 50, tzinfo=timezone.utc)           # 台北 12-01 23:59:50（L1 的 datetime 名稱已被本檔換成 _FixedDT）
        rej = client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=False, body=None, fetched_at=at, error_code=client.ERR_REJECTED, from_cooldown=True)
        monkeypatch.setattr(svc, "fetch_endpoint", lambda endpoint_id: rej)
        st = fresh_state()
        assert read(state=st).vm.state is FieldState.UNAVAILABLE              # NOW＝台北 12-02 22:00
        assert "2026-12-02" not in st.rejected_days and st.rejected_days <= {"2026-12-01"}

    @pytest.mark.parametrize("fetched_at,expected", [
        (datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc), {"2026-12-02"}),                     # 同日
        (datetime(2026, 12, 1, 15, 59, 50, tzinfo=timezone.utc), {"2026-12-01"}),                # 前一台北日的冷卻複本：不記今天
        (datetime(2026, 12, 2, 16, 0, 1, tzinfo=timezone.utc), {"2026-12-02", "2026-12-03"}),    # 晚於今天（取數途中跨午夜／時鐘偏差）：今天也記
        (datetime(2026, 12, 2, 14, 0), {"2026-12-02"}),                                           # naive：保守，只記今天
        (None, {"2026-12-02"}), ("2026-12-01T00:00:00+00:00", {"2026-12-02"}),                   # 型別不合：保守，只記今天
    ])
    def test_rejection_stop_days_rule(self, fetched_at, expected):
        class F:
            pass
        f = F()
        f.fetched_at = fetched_at
        assert svc._rejection_stop_days(f, date(2026, 12, 2)) == expected

    def test_rejection_stop_days_without_fetched_at_is_conservative(self):
        assert svc._rejection_stop_days(object(), date(2026, 12, 2)) == {"2026-12-02"}   # 沒有 fetched_at（契約被破壞）：只記今天

    def test_a_cooldown_replica_does_not_write_the_content_cooldown(self, monkeypatch):
        rep = client.OpenApiFetch(endpoint_id=ENDPOINT_FMTQIK, ok=False, body=None, fetched_at=_FixedDT.now(timezone.utc), error_code=client.ERR_TRANSIENT, from_cooldown=True)
        monkeypatch.setattr(svc, "fetch_endpoint", lambda endpoint_id: rep)
        st = fresh_state()
        for _ in range(3):
            assert read(state=st).vm.state is FieldState.UNAVAILABLE
        assert len(st.content_cooldown) == 0 and st.memo == {}

    def test_after_the_l1_cooldown_expires_a_fresh_success_is_shown_and_memoized(self):
        t, st = Transport(FakeResp(status=503), FakeResp()), fresh_state()
        read(t, state=st)
        read(t, state=st)
        client._DEFAULT_COOLDOWN.clear()
        c = read(t, state=st)
        assert c.vm.state is FieldState.OK and len(st.memo) == 1 and len(t.calls) == 3


class TestClockFailClosed:
    class RaisingTz(tzinfo):
        def utcoffset(self, dt):
            raise RuntimeError("tz broken")

        def dst(self, dt):
            return None

    class FlakyTz(tzinfo):
        """鎖外（`_is_aware` 驗證時）正常、**持鎖後**才拋例外：模擬「等鎖期間時鐘／時區壞掉」。"""
        def __init__(self, lock):
            self.lock = lock

        def utcoffset(self, dt):
            if self.lock.locked():
                raise RuntimeError("flaky")
            return timedelta(0)

        def dst(self, dt):
            return None

    def test_raising_tzinfo_is_a_bad_request_not_an_uncaught_exception(self):
        now = datetime(2026, 12, 2, 14, 0, tzinfo=self.RaisingTz())
        r = read(Transport(), now=now)
        assert not r.ok and r.reason_code == MD.REASON_BAD_REQUEST

    def test_naive_now_is_a_bad_request(self):
        r = read(Transport(), now=datetime(2026, 12, 2, 14, 0))
        assert not r.ok and r.reason_code == MD.REASON_BAD_REQUEST

    def test_extreme_datetime_never_crashes_and_never_shows_a_value(self):
        r = read(Transport(), now=datetime.max.replace(tzinfo=timezone.utc))        # 轉台北時區溢位 → 當作壞請求
        assert not r.ok and r.reason_code == MD.REASON_BAD_REQUEST
        r = read(Transport(), now=datetime.min.replace(tzinfo=timezone.utc))        # 可轉換，但資料日在「未來」→ 無法判定
        assert r.ok and not r.vm.has_value

    def test_clock_failure_after_the_lock_is_unavailable_and_never_fetches(self):
        t, st = Transport(), fresh_state()
        r = read(t, state=st, now=datetime(2026, 12, 2, 14, 0, tzinfo=self.FlakyTz(st.lock)))
        assert r.ok and r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert t.calls == [] and st.memo == {} and not st.lock.locked()

    def test_the_clock_is_read_again_after_the_lock_is_acquired(self, monkeypatch):
        """等鎖期間換日：取數用的台北日期是**持鎖後**重讀的時鐘（快路徑那一次只用來查 memo／當日停止）。"""
        reads = []
        real = svc.datetime

        class FakeDT(real):
            @classmethod
            def now(cls, tz=None):
                reads.append(st.lock.locked())
                return NOW
        monkeypatch.setattr(svc, "datetime", FakeDT)
        st = fresh_state()
        install(Transport())
        svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=st, **KW)
        assert reads and reads[-1] is True, reads                             # 最後一次讀時鐘（決定取數日期的那次）在持鎖狀態下
        assert reads.count(True) >= 1

    def test_keyboard_interrupt_is_not_swallowed(self, monkeypatch):
        monkeypatch.setattr(svc, "taipei_today", lambda now: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            read(Transport(), now=None)

    def test_fetched_at_conversion_overflow_is_undeterminable(self):
        fetched = datetime.max.replace(tzinfo=timezone.utc)                   # 轉台北時區會溢位
        res = TwseMarketDayResult(
            state="ok", endpoint_id=ENDPOINT_FMTQIK, source=SOURCE_BY_ENDPOINT[ENDPOINT_FMTQIK], fetched_at=fetched, as_of=date(2026, 12, 1),
            rows=(MarketFactsRow(date=date(2026, 12, 1), trade_volume_raw=1.0, trade_value_raw=1.0, transactions_raw=1.0,
                                 taiex_close_points=21000.5, change_points=-123.45, taiex_close_raw_text="21000.5", change_raw_text="-123.45"),),
            n_rows_received=1, reasons=(), error_code=None)
        assert svc._vm_from_result(res, date(2026, 12, 2)).state is JudgementState.UNDETERMINABLE


class TestCwdUnobtainableFailsClosed:
    """R23.172 N-A／O 缺口 (a)：取不到 cwd＝無法排除託管 → `hosted_runtime`（fail closed）。把 fallback 改成「cwd＝`/`」讓它通過＝紅。"""

    @pytest.mark.parametrize("op", ["probe", "read"])
    @pytest.mark.parametrize("exc", [FileNotFoundError("cwd gone"), PermissionError("denied"), OSError("io")])
    def test_getcwd_failure_is_hosted_runtime_and_never_fetches(self, monkeypatch, op, exc):
        def boom():
            raise exc
        monkeypatch.setattr(svc.os, "getcwd", boom)
        t, st = Transport(), fresh_state()
        r = read(t, state=st, request=req(op), cwd=None)                    # 不注入 cwd → 走 `os.getcwd()`
        assert not r.ok and r.reason_code == MD.REASON_HOSTED_RUNTIME and r.vm is None, (r, op)
        assert t.calls == [] and st.memo == {}

    def test_control_an_injected_cwd_never_calls_getcwd(self, monkeypatch):
        def boom():
            raise AssertionError("getcwd must not be called when cwd is injected")
        monkeypatch.setattr(svc.os, "getcwd", boom)
        assert read(Transport(), request=req("probe")).ok                   # 注入 cwd：閘門照常通過

    def test_control_a_working_getcwd_does_not_reject_for_this_reason(self, monkeypatch):
        monkeypatch.setattr(svc.os, "getcwd", lambda: "/tmp/o1a-fake-cwd")
        assert read(Transport(), request=req("probe"), cwd=None).ok


class TestClockSanityBeforeFetch:
    """R23.172 B8：取數**之前**的時鐘合理性檢查。不合理／不可讀 → 固定態、**上游 0 次呼叫**。

    ⚠️ 只擋「明顯不合理」的時鐘；**不**宣稱時間已精確同步（基線範圍內的偏差本檔看不出來）。
    """

    @staticmethod
    def _sys_clock(monkeypatch, fn):
        real = svc.datetime

        class FakeDT(real):
            @classmethod
            def now(cls, tz=None):
                return fn(tz)
        monkeypatch.setattr(svc, "datetime", FakeDT)

    @pytest.mark.parametrize("label,dt", [
        ("1970", datetime(1970, 1, 1, tzinfo=timezone.utc)),
        ("0001", datetime(1, 1, 1, tzinfo=timezone.utc)),
        ("2000", datetime(2000, 1, 1, tzinfo=timezone.utc)),
        ("2099", datetime(2099, 12, 31, tzinfo=timezone.utc)),
        ("2100", datetime(2100, 1, 1, tzinfo=timezone.utc)),
        ("baseline-1", datetime.combine(svc.CLOCK_BASELINE_DAY - timedelta(days=1), datetime.min.time(), tzinfo=TPE)),
        ("max+1", datetime.combine(svc.CLOCK_MAX_DAY + timedelta(days=1), datetime.min.time(), tzinfo=TPE)),
    ])
    def test_injected_implausible_now_never_fetches(self, label, dt):
        t, st = Transport(), fresh_state()
        r = read(t, state=st, now=dt)
        assert r.ok and r.vm.state is JudgementState.UNDETERMINABLE and "無法判定" in r.vm.status_text, label
        assert not r.vm.has_value and r.vm.close_text is None
        assert t.calls == [] and st.memo == {} and not st.lock.locked()

    @pytest.mark.parametrize("label,dt", [
        ("baseline", datetime.combine(svc.CLOCK_BASELINE_DAY, datetime.min.time(), tzinfo=TPE)),
        ("max", datetime.combine(svc.CLOCK_MAX_DAY, datetime.min.time(), tzinfo=TPE)),
        ("now", NOW),
    ])
    def test_boundaries_inside_the_range_are_allowed_to_fetch(self, label, dt):
        t = Transport()
        read(t, state=fresh_state(), now=dt)
        assert len(t.calls) == 2, label

    @pytest.mark.parametrize("label,value", [
        ("1970", datetime(1970, 1, 1, tzinfo=timezone.utc)), ("0001", datetime(1, 1, 1, tzinfo=timezone.utc)),
        ("2000", datetime(2000, 1, 1, tzinfo=timezone.utc)), ("2099", datetime(2099, 1, 1, tzinfo=timezone.utc)),
        ("2100", datetime(2100, 1, 1, tzinfo=timezone.utc)),
    ])
    def test_system_clock_implausible_never_fetches(self, monkeypatch, label, value):
        self._sys_clock(monkeypatch, lambda tz: value)
        t, st = Transport(), fresh_state()
        install(t)
        r = svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=st, **KW)
        assert r.ok and r.vm.state is JudgementState.UNDETERMINABLE and not r.vm.has_value, label
        assert t.calls == [] and st.memo == {}

    def test_system_clock_naive_datetime_never_fetches(self, monkeypatch):
        self._sys_clock(monkeypatch, lambda tz: datetime(2026, 12, 2, 14, 0))      # naive：不可信
        t, st = Transport(), fresh_state()
        install(t)
        r = svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=st, **KW)
        assert r.ok and r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert t.calls == [] and st.memo == {}

    def test_system_clock_with_tzinfo_that_has_no_offset_never_fetches(self, monkeypatch):
        class NoOffset(tzinfo):
            def utcoffset(self, dt):
                return None

            def dst(self, dt):
                return None
        self._sys_clock(monkeypatch, lambda tz: datetime(2026, 12, 2, 14, 0, tzinfo=NoOffset()))
        t = Transport()
        install(t)
        r = svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=fresh_state(), **KW)
        assert r.ok and r.vm.state is FieldState.UNAVAILABLE and t.calls == []

    @pytest.mark.parametrize("exc", [RuntimeError("clock broke"), OSError("no clock"), OverflowError("x"), ValueError("y")])
    def test_raising_system_clock_function_never_fetches(self, monkeypatch, exc):
        def boom(tz):
            raise exc
        self._sys_clock(monkeypatch, boom)
        t, st = Transport(), fresh_state()
        install(t)
        r = svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=st, **KW)
        assert r.ok and r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗"
        assert t.calls == [] and st.memo == {} and not st.lock.locked()

    def test_implausible_clock_does_not_serve_a_memo_either(self):
        """時鐘檢查在 memo 快路徑**之前**：時鐘壞掉時不回「看起來有效」的舊答案。"""
        t, st = Transport(), fresh_state()
        assert read(t, state=st).vm.has_value and len(t.calls) == 2
        r = read(t, state=st, now=datetime(1970, 1, 1, tzinfo=timezone.utc))
        assert r.vm.state is JudgementState.UNDETERMINABLE and not r.vm.has_value and len(t.calls) == 2

    def test_clock_that_turns_implausible_after_the_lock_never_fetches(self, monkeypatch):
        """快路徑讀到合理時鐘、持鎖後重讀變不合理（或反之）→ 以持鎖後那次為準，不取數。"""
        st = fresh_state()
        seq = iter([NOW, datetime(1970, 1, 1, tzinfo=timezone.utc)])
        self._sys_clock(monkeypatch, lambda tz: next(seq))
        t = Transport()
        install(t)
        r = svc.run_official_market_day(req("read"), environ=ENV_OK, now=None, state=st, **KW)
        assert r.ok and r.vm.state is JudgementState.UNDETERMINABLE and t.calls == [] and st.memo == {} and not st.lock.locked()

    def test_the_baseline_is_traceable_and_not_in_the_future_of_the_approval(self):
        assert svc.CLOCK_BASELINE_DAY == date(2026, 12, 1) and svc.CLOCK_GRACE_DAYS == 5 * 365
        assert svc.CLOCK_MAX_DAY == svc.CLOCK_BASELINE_DAY + timedelta(days=svc.CLOCK_GRACE_DAYS)
        assert svc.CLOCK_BASELINE_DAY <= NOW.astimezone(TPE).date() <= svc.CLOCK_MAX_DAY      # 測試用合成「現在」本身在基線內


class TestFormattingFailClosedThroughTheService:
    def _vm(self, taiex, chg="1.00"):
        return read(Transport(FakeResp(chunks=[body([row(taiex=taiex, chg=chg)])]))).vm

    def test_three_decimals_are_shown_in_full(self):
        vm = self._vm("21000.125", "-0.375")
        assert vm.close_text == "21,000.125" and vm.change_text == "-0.375"

    def test_negative_zero_keeps_its_sign_text(self):
        vm = self._vm("21000.50", "-0.0")
        assert vm.state is FieldState.OK and vm.change_text == "-0.00"

    def test_positive_zero_and_integers(self):
        vm = self._vm("21000", "0")
        assert vm.close_text == "21,000.00" and vm.change_text == "0.00"

    def test_a_value_with_more_than_15_significant_digits_is_undeterminable_and_not_memoized(self):
        t, st = Transport(FakeResp(chunks=[body([row(taiex="21000.123456789012345")])])), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is JudgementState.UNDETERMINABLE and vm.status_text == "⬜ 無法判定"
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text) == (None,) * 5
        assert st.memo == {}

    def test_a_tiny_change_is_shown_without_exponent_or_is_fail_closed(self):
        vm = self._vm("21000.50", "0.0000001")
        if vm.state is FieldState.OK:
            assert "e" not in vm.change_text.lower() and vm.change_text.startswith("0.0000001")
        else:
            assert vm.state is JudgementState.UNDETERMINABLE and vm.change_text is None

    def test_no_plus_sign_is_ever_guessed(self):
        vm = self._vm("21000.50", "+99.5")
        assert vm.change_text == "99.50" and "+" not in repr(vm)

    def test_large_value_inside_range_has_grouping(self):
        vm = self._vm("99999.99")
        assert vm.close_text == "99,999.99"


class TestRawStringPrecision:
    """R23.172 N-B6（O 反例）：顯示必須能由 L1 帶來的**字串值**證明未丟位數。float 轉換會悄悄丟掉的字串（`12.0000000000000004`、`21000.5000000000000001`）→ 無法判定，不顯示。
    ⚠️ 只證明「顯示＝L1 字串值的十進位數字」；官方帶前導「+」時顯示會去掉「+」（不補猜、不聲稱保留官方字元）。"""

    @staticmethod
    def _vm_str(taiex, chg="1.00", state=None):
        return read(Transport(FakeResp(chunks=[body([row(taiex=taiex, chg=chg)])])), state=fresh_state() if state is None else state).vm   # 每次新狀態：不吃前一次的 memo

    @staticmethod
    def _vm_json_number(taiex_literal: bytes, chg_literal: bytes = b"1.00"):
        raw = (b'[{"Date":"' + AS_OF_ROW.encode() + b'","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":' + taiex_literal
               + b',"Change":' + chg_literal + b'}]')
        return read(Transport(FakeResp(chunks=[raw])), state=fresh_state()).vm

    @pytest.mark.parametrize("taiex,chg", [("21000.5000000000000001", "1.00"), ("21000.50", "12.0000000000000004"),
                                           ("21000.5000000000000001", "12.0000000000000004")])
    def test_o_counterexamples_as_strings_are_fail_closed(self, taiex, chg):
        t, st = Transport(FakeResp(chunks=[body([row(taiex=taiex, chg=chg)])])), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is JudgementState.UNDETERMINABLE and not vm.has_value, (taiex, chg)
        assert (vm.close_text, vm.change_text, vm.as_of, vm.fetched_at_text, vm.source_text) == (None,) * 5
        assert st.memo == {} and len(t.calls) == 1

    @pytest.mark.parametrize("literal,which", [(b"21000.5000000000000001", "taiex"), (b"12.0000000000000004", "chg")])
    def test_o_counterexamples_as_json_numbers_are_fail_closed(self, literal, which):
        vm = self._vm_json_number(literal) if which == "taiex" else self._vm_json_number(b"21000.50", literal)
        assert vm.state is JudgementState.UNDETERMINABLE and not vm.has_value

    def test_control_the_float_path_alone_would_have_shown_them(self):
        """對照組：只看 float 的 `repr`，這兩個字串會被顯示成看似正常的數字（也就是為什麼要改用字串值）。"""
        assert MD.format_points(float("21000.5000000000000001")) == "21,000.50"
        assert MD.format_points(float("12.0000000000000004")) == "12.00"

    def test_fifteen_significant_digits_are_still_shown_and_sixteen_are_not(self):
        ok = self._vm_str("21000.5", "123456789012.345")                          # 15 位
        assert ok.state is FieldState.OK and ok.change_text == "123,456,789,012.345"
        assert self._vm_str("21000.5", "1234567890123.456").state is JudgementState.UNDETERMINABLE      # 16 位

    def test_trailing_zeros_of_the_string_are_kept_not_trimmed(self):
        vm = self._vm_str("21000.500", "-0.250")
        assert vm.close_text == "21,000.500" and vm.change_text == "-0.250"

    def test_a_leading_plus_is_dropped_and_never_guessed_back(self):
        vm = self._vm_str("21000.50", "+270.5")
        assert vm.change_text == "270.50" and "+" not in vm.change_text and "+" not in repr(vm)

    def test_json_number_literals_are_shown_by_their_text(self):
        vm = self._vm_json_number(b"21000.50", b"-0.0")
        assert vm.state is FieldState.OK and vm.close_text == "21,000.50" and vm.change_text == "-0.00"
        vm = self._vm_json_number(b"21000", b"5")
        assert vm.close_text == "21,000.00" and vm.change_text == "5.00"

    @pytest.mark.parametrize("literal,shown", [(b"0.5", "0.50"), (b"-0.5", "-0.50"), (b"0.05", "0.05"), (b"0.0", "0.00")])
    def test_json_decimal_below_one_is_shown_not_made_undeterminable(self, literal, shown):
        """O Gate 牙口缺口 1（L1→L3 端到端）：JSON 小數 `0.x` 必須照常顯示；若 L1 字面文字被去前導零（`.5`），整批會變「無法判定」。"""
        vm = self._vm_json_number(b"21000.50", literal)
        assert vm.state is FieldState.OK and vm.change_text == shown

    def test_json_integer_minus_zero_is_shown_as_minus_zero(self):
        """O Gate 牙口缺口 2（L1→L3 端到端）：JSON 整數 `-0` 顯示「-0.00」（負號保留，與 `-0.0` 一致）；不得被正規化成「0.00」。"""
        vm = self._vm_json_number(b"21000", b"-0")
        assert vm.state is FieldState.OK and vm.change_text == "-0.00"
        assert self._vm_json_number(b"21000", b"0").change_text == "0.00"                   # 對照組

    @staticmethod
    def _result(**row_kw):
        base = dict(date=date(2026, 12, 1), trade_volume_raw=1.0, trade_value_raw=1.0, transactions_raw=1.0, taiex_close_points=21000.5,
                    change_points=-123.45)
        base.update(row_kw)
        return TwseMarketDayResult(
            state="ok", endpoint_id=ENDPOINT_FMTQIK, source=SOURCE_BY_ENDPOINT[ENDPOINT_FMTQIK], fetched_at=NOW, as_of=date(2026, 12, 1),
            rows=(MarketFactsRow(**base),), n_rows_received=1, reasons=(), error_code=None)

    @pytest.mark.parametrize("kw", [{}, {"taiex_close_raw_text": "21000.5"}, {"change_raw_text": "-123.45"}])
    def test_a_row_without_both_string_values_is_fail_closed(self, kw):
        assert svc._vm_from_result(self._result(**kw), date(2026, 12, 2)).state is JudgementState.UNDETERMINABLE

    def test_control_a_row_with_both_string_values_is_shown(self):
        ok = svc._vm_from_result(self._result(taiex_close_raw_text="21000.5", change_raw_text="-123.45"), date(2026, 12, 2))
        assert ok.state is FieldState.OK and ok.close_text == "21,000.50" and ok.change_text == "-123.45"

    def test_a_string_value_that_disagrees_with_the_float_is_fail_closed(self):
        res = self._result(taiex_close_raw_text="21999.5", change_raw_text="-123.45")
        assert svc._vm_from_result(res, date(2026, 12, 2)).state is JudgementState.UNDETERMINABLE


class TestWording:
    """文件／程式註解／Copy 不得宣稱官方限制；本檔的限頻是本專案自訂的保守規則。"""
    _BANNED = ("官方每日限" + "一次", "全域" + "限頻", "每營業日" + "一次", "全域每營業日")

    def _files(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[1]
        rels = ("shared/ui2_contract/official_market_day.py", "src/services/official_market_day_service.py", "src/ui2/components/html.py",
                "src/ui2/views/market.py", "src/ui2/shell/app.py", "app_ui2.py")
        return [(r, (root / r).read_text(encoding="utf-8")) for r in rels]

    def test_no_banned_phrases_in_source_and_comments(self):
        for rel, text in self._files():
            for b in self._BANNED:
                assert b not in text, (rel, b)

    def test_dec181_followup_note_exists_quotes_the_customer_verbatim_and_has_no_banned_phrase(self):
        import pathlib
        root = pathlib.Path(__file__).resolve().parents[1]
        text = (root / "docs/DECISIONS.md").read_text(encoding="utf-8")
        head = "#### DEC-181 後續紀錄（append-only；R23.162"
        assert text.count(head) == 1
        note = text[text.index(head):]
        quote = "核准O-1a方案、正式單一caller、DEC-181本機隔離單次取數例外、線框與Copy及DG-PIT單日原值用途，依原Gate交B施工。"
        assert f"> {quote}\n" in note
        assert "issuecomment-7352046385" in note
        for b in self._BANNED:
            assert b not in note, b
        assert "不新增 DEC 編號" in note and "不擴寫任何客戶沒說過的授權" in note


class TestContentCooldownIntegration:
    """「取到但內容不可用」（空／無效／範圍外／格式 fail closed）的冷卻：連按不重打、過期後可再試、成功即解除、memo 優先。"""

    @pytest.mark.parametrize("raw", [b"[]", b"not json", b'[{"Date":"1151201","TradeVolume":"1","TradeValue":"1","Transaction":"1","TAIEX":"--","Change":"1"}]'])
    def test_repeated_clicks_send_one_request_for_every_unusable_kind(self, raw):
        t, st = Transport(FakeResp(chunks=[raw])), fresh_state()
        first = read(t, state=st).vm
        for _ in range(7):
            assert read(t, state=st).vm == first
        assert len(t.calls) == 1 and st.memo == {}

    def test_assembly_stage_failure_is_also_cooled_down(self):
        """L1 解析成功、但呈現層 fail closed（17 位有效數字）：同樣冷卻、不入 memo。"""
        t, st = Transport(FakeResp(chunks=[body([row(taiex="21000.12345678901")])])), fresh_state()
        assert read(t, state=st).vm.state is JudgementState.UNDETERMINABLE
        assert read(t, state=st).vm.state is JudgementState.UNDETERMINABLE
        assert len(t.calls) == 1 and st.memo == {}

    def test_cooldown_expiry_allows_one_more_read_and_success_then_memoizes(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), FakeResp()), fresh_state()
        read(t, state=st)
        st.content_cooldown.seconds = 0.0                                     # 紀錄立即過期（FailCooldown 在查詢時才用當下的 seconds）
        st.content_cooldown.max_seconds = None
        assert read(t, state=st).vm.state is FieldState.OK and len(t.calls) == 3
        assert len(st.memo) == 1 and len(st.content_cooldown) == 0
        read(t, state=st)
        assert len(t.calls) == 3

    def test_cooldown_hits_neither_refresh_nor_extend(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), FakeResp(chunks=[b"[]"]), FakeResp()), fresh_state()
        read(t, state=st)
        for _ in range(5):
            read(t, state=st)                                                 # 冷卻命中：不打、不續期
        assert len(t.calls) == 1
        st.content_cooldown.seconds = 0.0
        st.content_cooldown.max_seconds = None
        read(t, state=st)
        assert len(t.calls) == 2

    def test_a_memo_hit_wins_over_any_leftover_cooldown(self):
        t, st = Transport(), fresh_state()
        ok = read(t, state=st)
        st.content_cooldown.fail((ENDPOINT_FMTQIK, "2026-12-02"), 0, svc._empty_vm(FieldState.MISSING))
        assert read(t, state=st).vm == ok.vm and len(t.calls) == 2

    def test_cooldown_is_keyed_by_taipei_date_so_a_new_day_reads_again(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), FakeResp()), fresh_state()
        read(t, state=st, now=datetime(2026, 12, 2, 15, 59, tzinfo=timezone.utc))
        assert len(t.calls) == 1
        assert read(t, state=st, now=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)).vm.state is FieldState.OK    # 台北 12-03
        assert len(t.calls) == 3

    def test_sixteen_concurrent_clicks_on_unusable_content_send_one_request(self):
        t, st = Transport(FakeResp(chunks=[b"[]"]), delay=0.1), fresh_state()
        out = [None] * 16
        gate = threading.Barrier(16)

        def work(i):
            gate.wait(timeout=5)
            out[i] = read(t, state=st)
        ths = [threading.Thread(target=work, args=(i,)) for i in range(16)]
        [th.start() for th in ths]
        [th.join(timeout=30) for th in ths]
        assert len(t.calls) == 1
        assert any(r.vm.state is FieldState.MISSING for r in out)
        assert all(r.vm.state is FieldState.MISSING or (r.vm.state is FieldState.UNAVAILABLE and r.vm.status_text == "讀取失敗") for r in out)

    def test_flag_off_concurrent_clicks_never_fetch(self):
        t = Transport()
        ths = [threading.Thread(target=lambda: read(t, environ={})) for _ in range(8)]
        [th.start() for th in ths]
        [th.join(timeout=10) for th in ths]
        assert t.calls == []

    def test_fetch_failure_is_not_cooled_by_the_content_cooldown(self):
        t, st = Transport(FakeResp(status=503)), fresh_state()
        read(t, state=st)
        assert len(st.content_cooldown) == 0                                  # 抓取失敗只走 L1 冷卻／當日停止


class TestTheCallerIsTheOnlyThinEntry:
    def test_public_surface(self):
        public = {n for n in dir(svc) if not n.startswith("_") and callable(getattr(svc, n)) and getattr(getattr(svc, n), "__module__", "") == svc.__name__}
        assert public == {"MarketDayState", "run_official_market_day", "taipei_today"}

    def test_the_only_injection_point_is_the_l1_module_level_default_transport(self, monkeypatch):
        calls = []

        def fake_real(url, *, headers, timeout):
            calls.append(url)
            return FakeResp()
        monkeypatch.setattr(client, "_default_transport", fake_real)
        assert svc.run_official_market_day(req("read"), environ=ENV_OK, now=NOW, **KW).vm.state is FieldState.OK
        assert calls == [client.URL_FMTQIK, client.URL_MI_5MINS_HIST]

    def test_run_official_market_day_takes_no_transport_or_cooldown_parameters(self):
        import inspect
        params = set(inspect.signature(svc.run_official_market_day).parameters)
        assert not ({"transport", "now_utc", "cooldown", "fetch_cooldown"} & params)

    def test_endpoint_constant_is_fmtqik(self):
        assert ENDPOINT_FMTQIK == "fmtqik"


# ═════════════════════ O-1b：第二端點（MI_5MINS_HIST 開高低收）＋同日收盤對帳 ═════════════════════
def _no_ohlc(vm) -> bool:
    """開高低收為「無法判定」且四個欄位全 None（⛔ 補 0）。"""
    return (vm.ohlc_state is JudgementState.UNDETERMINABLE and vm.open_text is None and vm.high_text is None
            and vm.low_text is None and vm.ohlc_source_text is None)


class TestOhlcSecondEndpoint:
    def test_success_shows_official_ohlc_with_raw_precision_and_its_own_credit(self):
        t = Transport()
        vm = read(t).vm
        assert vm.ohlc_state is FieldState.OK
        assert (vm.open_text, vm.high_text, vm.low_text) == ("20,900.10", "21,100.00", "20,800.00")
        assert vm.ohlc_source_text == MD.source_credit_ohlc("2026-12-01")
        assert vm.close_text == "21,000.50" and vm.change_text == "-123.45"                         # 收盤欄逐欄照舊
        assert t.calls == [client.URL_FMTQIK, client.URL_MI_5MINS_HIST]                            # 先收盤、再開高低收；每端點恰 1

    def test_total_get_is_two_across_repeated_and_multi_session_clicks(self):
        t, st = Transport(), fresh_state()
        first = read(t, state=st)
        for _ in range(10):
            assert read(t, state=st).vm == first.vm
        assert len(t.fm_calls) == 1 and len(t.oh_calls) == 1 and len(t.calls) == 2

    def test_total_get_is_two_under_concurrency(self):
        t, st = Transport(delay=0.2), fresh_state()
        install(t)
        gate = threading.Barrier(12)
        out: list = [None] * 12

        def work(i):
            gate.wait(timeout=5)
            out[i] = read(state=st)
        ths = [threading.Thread(target=work, args=(i,)) for i in range(12)]
        [th.start() for th in ths]
        [th.join(timeout=20) for th in ths]
        assert len(t.fm_calls) == 1 and len(t.oh_calls) == 1, t.calls
        assert sum(1 for r in out if r.vm.ohlc_state is FieldState.OK) >= 1

    @pytest.mark.parametrize("fm", [FakeResp(status=503), FakeResp(status=403), FakeResp(status=429), FakeResp(chunks=[b"[]"]),
                                    FakeResp(chunks=[body([row(taiex="2000000.00")])])])
    def test_no_ohlc_request_when_the_close_is_not_displayable(self, fm):
        t, st = Transport(fm), fresh_state()
        vm = read(t, state=st).vm
        assert not vm.has_value and _no_ohlc(vm)
        assert t.oh_calls == [] and st.ohlc_memo == {} and st.memo == {}

    @pytest.mark.parametrize("status", [403, 429])
    def test_ohlc_endpoint_rejected_stops_both_endpoints_for_the_taipei_day(self, status):
        t, st = Transport(ohlc=[FakeResp(status=status)]), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is FieldState.OK and vm.close_text == "21,000.50" and _no_ohlc(vm)         # 收盤不受影響
        assert st.rejected_days == {"2026-12-02"} and len(st.memo) == 1 and st.ohlc_memo == {}
        client._DEFAULT_COOLDOWN.clear()
        for hours in (0, 0.5, 1, 1.9):
            again = read(t, state=st, now=NOW + timedelta(hours=hours)).vm
            assert again.close_text == "21,000.50" and _no_ohlc(again)
        assert len(t.fm_calls) == 1 and len(t.oh_calls) == 1                                       # 兩端點當日皆零新增 GET
        client._DEFAULT_COOLDOWN.clear()
        nxt = read(t, state=st, now=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc)).vm          # 台北 12-03：解除
        assert len(t.fm_calls) == 2 and nxt.state is FieldState.OK

    @pytest.mark.parametrize("fail", [FakeResp(status=503), FakeResp(status=500), TimeoutError("oh-marker")])
    def test_ohlc_failure_leaves_the_close_intact_and_retries_only_the_ohlc_endpoint(self, fail):
        t, st = Transport(ohlc=[fail, ohlc_resp()]), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is FieldState.OK and vm.close_text == "21,000.50" and vm.change_text == "-123.45" and _no_ohlc(vm)
        assert "oh-marker" not in repr(vm)
        close_memo = dict(st.memo)
        assert len(close_memo) == 1 and st.rejected_days == set()
        client._DEFAULT_COOLDOWN.clear()
        ok = read(t, state=st).vm
        assert len(t.fm_calls) == 1 and len(t.oh_calls) == 2                                       # 只重試開高低收，收盤端點不再打
        assert ok.ohlc_state is FieldState.OK and ok.close_text == vm.close_text
        assert st.memo == close_memo                                                               # 收盤 memo 未被破壞

    @pytest.mark.parametrize("rows", [[], [ohlc_row(c="21001.00")], [ohlc_row(d="1151130")], [ohlc_row(c="20999.99")],
                                      [{"Date": AS_OF_ROW, "OpeningIndex": "", "HighestIndex": "x", "LowestIndex": "y", "ClosingIndex": "21000.50"}]])
    def test_reconciliation_failure_or_unusable_ohlc_is_undeterminable_and_never_a_zero(self, rows):
        t, st = Transport(ohlc=[ohlc_resp(rows), ohlc_resp()]), fresh_state()
        vm = read(t, state=st).vm
        assert vm.state is FieldState.OK and vm.close_text == "21,000.50" and _no_ohlc(vm)
        assert st.ohlc_memo == {} and len(st.memo) == 1
        again = read(t, state=st).vm                                                               # 本檔冷卻內：不重打
        assert _no_ohlc(again) and again.close_text == "21,000.50" and len(t.oh_calls) == 1
        st.content_cooldown.clear()
        client._DEFAULT_COOLDOWN.clear()
        assert read(t, state=st).vm.ohlc_state is FieldState.OK and len(t.oh_calls) == 2 and len(t.fm_calls) == 1

    def test_non_json_ohlc_response_is_classified_by_l1_and_never_shows_values(self):
        t, st = Transport(ohlc=[FakeResp(content_type="text/html")]), fresh_state()
        vm = read(t, state=st).vm
        assert vm.close_text == "21,000.50" and _no_ohlc(vm) and len(st.memo) == 1 and st.ohlc_memo == {}
        client._DEFAULT_COOLDOWN.clear()
        read(t, state=st)
        assert len(t.oh_calls) == 1 and len(t.fm_calls) == 1                                        # 不重試、不降級

    def test_ohlc_dated_on_another_day_than_the_close_is_never_shown(self):
        other = [ohlc_row(d="1151130")]
        vm = read(Transport(ohlc=[ohlc_resp(other)])).vm
        assert _no_ohlc(vm) and vm.as_of == "2026-12-01"

    def test_lock_busy_returns_the_close_memo_not_a_failure_and_makes_no_request(self):
        t, st = Transport(ohlc=[FakeResp(status=503)]), fresh_state()
        first = read(t, state=st).vm
        assert first.state is FieldState.OK and _no_ohlc(first)
        client._DEFAULT_COOLDOWN.clear()
        st.lock.acquire()
        try:
            done, r, _ = _run_with_deadline(lambda: read(t, state=st), seconds=2.0)
        finally:
            st.lock.release()
        assert done and r.vm == first and r.vm.close_text == "21,000.50"
        assert len(t.calls) == 2

    def test_cooled_down_ohlc_does_not_damage_the_close_memo_across_days(self):
        t, st = Transport(ohlc=[FakeResp(status=503)]), fresh_state()
        read(t, state=st)
        read(t, state=st, now=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc))                  # 台北 12-03
        assert [k[1] for k in st.memo] == ["2026-12-03"] and [k[1] for k in st.facts_memo] == ["2026-12-03"]
        assert st.ohlc_memo == {} or [k[1] for k in st.ohlc_memo] == ["2026-12-03"]

    def test_the_ohlc_endpoint_response_never_leaks_volume_or_value(self):
        vm = read(Transport()).vm
        text = repr(vm)
        assert VOLUME_MARK not in text and "55555555555" not in text

    def test_an_ohlc_content_cooldown_does_not_block_the_close_endpoint_on_a_new_day(self):
        t, st = Transport(ohlc=[ohlc_resp([])]), fresh_state()
        read(t, state=st)
        assert len(st.content_cooldown) == 1                                                        # 只有開高低收那把鑰匙
        read(t, state=st, now=datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc))                    # 台北 12-03：兩端點各再一次
        assert len(t.fm_calls) == 2 and len(t.oh_calls) == 2

    def test_defense_in_depth_a_day_stop_set_between_the_fast_path_and_the_lock_still_blocks_the_ohlc_request(self):
        """競態縱深：快路徑通過後、持鎖前，別的 session 把本日記成「已被拒絕」→ `_read_locked` 仍不得發開高低收請求（收盤 memo 照回）。"""
        t, st = Transport(ohlc=[FakeResp(status=503)]), fresh_state()
        first = read(t, state=st).vm
        assert first.state is FieldState.OK and len(t.calls) == 2
        client._DEFAULT_COOLDOWN.clear()
        st.content_cooldown.clear()
        st.rejected_days.add("2026-12-02")
        _CLOCK[0] = NOW
        vm = svc._read_locked(st, NOW)
        assert vm == first and len(t.calls) == 2                                                    # 零新增 GET
