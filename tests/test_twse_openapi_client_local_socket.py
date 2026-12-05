"""tests/test_twse_openapi_client_local_socket.py — L1 `twse_openapi_client` 的**真 socket** 行為（O Gate Y1／Y2／B3）。

只連 `127.0.0.1`（測試內自建的單次 HTTP 伺服器執行緒）；任何非 loopback 連線一律被本檔 autouse 守衛擋下。
`threading`／`socket`／`http.server` 等**只出現在本測試檔**，production 檔不新增任何 import（`test_allowed_import_sets` 不動）。

做法：把 L1 的固定允許清單**在測試內**暫時指向本機伺服器（`monkeypatch.setitem(ALLOWED_URLS, …)`），其餘全部走 production 預設路徑
（真 `_new_session`、真 `_default_transport`、真 `requests`／urllib3／http.client），所以量到的是正式程式的行為，不是假物件。
客戶端實際讀進來的位元組數以「測試執行緒的 socket recv 計數」量測（伺服器端送出量會被核心 socket 緩衝吸收，不可靠）。
"""
from __future__ import annotations

import gzip
import socket
import threading
import time
from datetime import datetime, timedelta, timezone

import pytest

from shared.fail_cooldown import FailCooldown
from src.data.stock import twse_market_day as md
from src.data.stock import twse_openapi_client as c

NOW = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
TEN_MB = 10 * 1024 * 1024
#: 「合理小量」上限：狀態行＋標頭＋http.client 緩衝一次填入的量（實測遠小於此）；未修正時 3xx 會讀滿 10 MB。
SMALL_READ_LIMIT = 256 * 1024
GOOD_JSON = b'[{"Date":"1151202","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":"21000.50","Change":"-1.00"}]'
#: O-1b：開高低收端點的合成回應（資料日與 GOOD_JSON 相同、收盤 21000.50 與 FMTQIK 的 TAIEX 對帳通過）。
GOOD_OHLC_JSON = b'[{"Date":"1151202","OpeningIndex":"20900.10","HighestIndex":"21100.00","LowestIndex":"20800.00","ClosingIndex":"21000.50"}]'


# ───────────────────────── 本機伺服器（可多次連線、如實計數）─────────────────────────
class OneShotServer:
    """在 127.0.0.1 隨機埠**持續** accept（QA Y-3：舊版只 accept 一次，後續連線卡在 backlog、不被計數 → `connections == 1` 抓不到多打）。

    每個連線各開一個處理執行緒：讀完請求標頭後呼叫 `behaviours[第 i 個連線]`（超出清單長度者沿用最後一個）；送不出去（對方已關）即結束。
    `state["connections"]` ＝ **實際 accept 到的連線數**（含多打的連線）。類名保留以免改動既有呼叫端。"""

    def __init__(self, behaviour, *more_behaviours):
        self.behaviours = (behaviour,) + more_behaviours
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(16)
        self.port = self.sock.getsockname()[1]
        self.state = {"sent": 0, "connections": 0, "request": b"", "requests": [], "stop": threading.Event()}
        self._lock = threading.Lock()
        self._handlers: list[threading.Thread] = []
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1/exchangeReport/FMTQIK"

    def _run(self):
        self.sock.settimeout(0.2)
        while not self.state["stop"].is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            with self._lock:
                idx = self.state["connections"]
                self.state["connections"] += 1
            h = threading.Thread(target=self._handle, args=(conn, self.behaviours[min(idx, len(self.behaviours) - 1)]), daemon=True)
            self._handlers.append(h)
            h.start()

    def _handle(self, conn, behaviour):
        conn.settimeout(30)
        try:
            buf = b""
            while b"\r\n\r\n" not in buf:
                part = conn.recv(4096)
                if not part:
                    return
                buf += part
            with self._lock:
                self.state["request"] = buf
                self.state["requests"].append(buf)
            behaviour(conn, self.state)
        except OSError:
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def close(self):
        self.state["stop"].set()
        try:
            self.sock.close()
        except OSError:
            pass
        self.thread.join(timeout=15)
        for h in self._handlers:
            h.join(timeout=15)


def send(conn, state, data: bytes) -> None:
    conn.sendall(data)
    state["sent"] += len(data)


def head(status: str, headers: dict) -> bytes:
    lines = [f"HTTP/1.1 {status}"] + [f"{k}: {v}" for k, v in headers.items()] + ["", ""]
    return "\r\n".join(lines).encode("latin-1")


def big_body_after(status: str, extra_headers: dict | None = None, total: int = TEN_MB):
    def behaviour(conn, state):
        h = {"Content-Type": "application/json", "Content-Length": str(total), "Connection": "close"}
        h.update(extra_headers or {})
        send(conn, state, head(status, h))
        block = b"x" * 65536
        left = total
        while left > 0 and not state["stop"].is_set():
            n = min(left, len(block))
            send(conn, state, block[:n])
            left -= n
    return behaviour


# ───────────────────────── 守衛與量測夾具 ─────────────────────────
@pytest.fixture(autouse=True)
def _loopback_only(monkeypatch):
    """非 loopback 的連線一律擋下並記錄（本檔只准連 127.0.0.1）。"""
    real_connect = socket.socket.connect
    bad: list = []

    def guarded(self, address, *a, **k):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            bad.append(str(host))
            raise AssertionError("本檔只准連 loopback")
        return real_connect(self, address, *a, **k)
    monkeypatch.setattr(socket.socket, "connect", guarded)
    c._DEFAULT_COOLDOWN.clear()
    yield
    c._DEFAULT_COOLDOWN.clear()
    assert bad == [], bad


@pytest.fixture
def client_reads(monkeypatch):
    """計數**測試執行緒**（客戶端）從 socket 實際讀進的位元組（recv／recv_into）；伺服器執行緒不計。"""
    me = threading.get_ident()
    counter = {"bytes": 0}
    real_recv_into, real_recv = socket.socket.recv_into, socket.socket.recv

    def recv_into(self, buffer, nbytes=0, flags=0):
        n = real_recv_into(self, buffer, nbytes, flags)
        if threading.get_ident() == me:
            counter["bytes"] += n
        return n

    def recv(self, bufsize, flags=0):
        data = real_recv(self, bufsize, flags)
        if threading.get_ident() == me:
            counter["bytes"] += len(data)
        return data
    monkeypatch.setattr(socket.socket, "recv_into", recv_into)
    monkeypatch.setattr(socket.socket, "recv", recv)
    return counter


@pytest.fixture
def sessions(monkeypatch):
    """記錄 production `_new_session` 建出的每個 Session 及其 close 次數（Session 必須仍被關閉）。"""
    made: list = []
    real_new = c._new_session

    def _make():
        s = real_new()
        rec = {"session": s, "closed": 0}
        orig_close = s.close

        def _close():
            rec["closed"] += 1
            orig_close()
        s.close = _close
        made.append(rec)
        return s
    monkeypatch.setattr(c, "_new_session", _make)
    return made


@pytest.fixture
def serve(monkeypatch):
    servers: list = []

    def _start(behaviour, *more_behaviours, endpoint=md.ENDPOINT_FMTQIK):
        srv = OneShotServer(behaviour, *more_behaviours)
        servers.append(srv)
        monkeypatch.setitem(c.ALLOWED_URLS, endpoint, srv.url)        # 只在本測試內指向本機；其餘全走 production 預設路徑
        return srv
    yield _start
    for s in servers:
        s.close()


def fetch_default(endpoint=md.ENDPOINT_FMTQIK):
    return c.fetch_endpoint(endpoint, now_utc=NOW, cooldown=FailCooldown())


# ═════════════════════ Y2：非 200 回應 requests 不再讀主體（http.client 標頭緩衝至多約 8 KiB） ═════════════════════
class TestNon200BodyIsNeverRead:
    @pytest.mark.parametrize("status", ["301 Moved Permanently", "302 Found", "303 See Other", "307 Temporary Redirect",
                                        "308 Permanent Redirect"])
    def test_redirect_with_10mb_body_reads_only_a_small_amount_and_is_rejected(self, serve, client_reads, sessions, status):
        srv = serve(big_body_after(status, {"Location": "https://redirect.invalid/elsewhere"}))
        t0 = time.monotonic()
        res = fetch_default()
        assert (res.ok, res.error_code, res.body) == (False, c.ERR_REJECTED, None)
        assert client_reads["bytes"] <= SMALL_READ_LIMIT, client_reads["bytes"]          # 未修正時＝讀滿 10 MB（resolve_redirects 的 resp.content）
        assert time.monotonic() - t0 < 10
        assert srv.state["connections"] == 1                                             # 單次、未跟轉址
        assert len(sessions) == 1 and sessions[0]["closed"] >= 1                         # Session 仍被關閉
        assert "redirect.invalid" not in repr(res)

    @pytest.mark.parametrize("status,code", [("403 Forbidden", c.ERR_REJECTED), ("404 Not Found", c.ERR_REJECTED),
                                             ("429 Too Many Requests", c.ERR_REJECTED),          # R23.170：429 歸 rejected（L3 當日停止）
                                             ("500 Internal Server Error", c.ERR_TRANSIENT),
                                             ("503 Service Unavailable", c.ERR_TRANSIENT)])
    def test_other_non_200_with_10mb_body_reads_only_a_small_amount(self, serve, client_reads, sessions, status, code):
        serve(big_body_after(status))
        res = fetch_default()
        assert (res.ok, res.error_code) == (False, code)
        assert client_reads["bytes"] <= SMALL_READ_LIMIT, client_reads["bytes"]
        assert len(sessions) == 1 and sessions[0]["closed"] >= 1

    def test_the_hook_closes_the_response_before_raising_and_200_passes_through(self):
        class R:
            def __init__(self, status):
                self.status_code, self.closed = status, 0

            def close(self):
                self.closed += 1
        ok = R(200)
        assert c._reject_non_ok_response(ok) is ok and ok.closed == 0
        for status, code in ((302, c.ERR_REJECTED), (404, c.ERR_REJECTED), (429, c.ERR_REJECTED), (503, c.ERR_TRANSIENT), ("200", c.ERR_REJECTED),
                             (True, c.ERR_REJECTED), (None, c.ERR_REJECTED)):
            r = R(status)
            with pytest.raises(c._Fail) as ei:
                c._reject_non_ok_response(r)
            assert ei.value.code == code and r.closed == 1

    def test_a_200_json_response_still_works_end_to_end(self, serve, sessions):
        def ok(conn, state):
            send(conn, state, head("200 OK", {"Content-Type": "application/json", "Content-Length": str(len(GOOD_JSON)),
                                               "Connection": "close"}) + GOOD_JSON)
        serve(ok)
        res = fetch_default()
        assert res.ok and res.body == GOOD_JSON
        assert len(sessions) == 1 and sessions[0]["closed"] >= 1


# ═════════════════════ Y1：200 主體涓滴有真正的總時限（主體階段） ═════════════════════
#: 測試用總時限（monkeypatch 調小）與容許誤差：每次 recv 的 timeout ≤ 剩餘時間＋`MIN_RECV_TIMEOUT_SECONDS`，另加本機排程誤差。
TEST_DEADLINE = 1.0
TOLERANCE = 0.8
#: 伺服器最多滴多久（秒）才自行停止；未修正時客戶端會一路讀到這裡（遠超過 TEST_DEADLINE＋TOLERANCE），突變自檢因此有界。
DRIP_FOR = 8.0
DRIP_EVERY = 0.2


def drip(prefix: bytes, piece_iter):
    def behaviour(conn, state):
        send(conn, state, prefix)
        end = time.monotonic() + DRIP_FOR
        for piece in piece_iter():
            if time.monotonic() > end or state["stop"].is_set():
                return
            send(conn, state, piece)
            time.sleep(DRIP_EVERY)
    return behaviour


def _bytes_one_by_one(data: bytes):
    return lambda: (data[i:i + 1] for i in range(len(data)))


@pytest.fixture
def short_deadline(monkeypatch):
    monkeypatch.setattr(c, "TOTAL_DEADLINE_SECONDS", TEST_DEADLINE)


class TestBodyDripHasATotalDeadline:
    def _timed(self):
        t0 = time.monotonic()
        res = fetch_default()
        return res, time.monotonic() - t0

    def test_identity_body_dripping_one_byte_every_200ms_is_cut_at_the_total_deadline(self, serve, sessions, short_deadline):
        body = b"[" + b" " * 100_000 + b"]"
        serve(drip(head("200 OK", {"Content-Type": "application/json", "Content-Length": str(len(body)), "Connection": "close"}),
                   _bytes_one_by_one(body)))
        res, elapsed = self._timed()
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT)
        assert elapsed <= TEST_DEADLINE + TOLERANCE, elapsed
        assert len(sessions) == 1 and sessions[0]["closed"] >= 1

    def test_chunked_body_whose_chunk_size_line_drips_is_cut_at_the_total_deadline(self, serve, short_deadline):
        """chunk 長度行由 http.client 以 readline 逐次 recv：只在 read1 之間檢查（或只在讀前設一次 timeout）擋不住；必須每次 recv 都受剩餘時間約束。"""
        serve(drip(head("200 OK", {"Content-Type": "application/json", "Transfer-Encoding": "chunked", "Connection": "close"}),
                   lambda: (b"0" for _ in range(100_000))))
        res, elapsed = self._timed()
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT)
        assert elapsed <= TEST_DEADLINE + TOLERANCE, elapsed

    def test_gzip_body_dripping_is_cut_at_the_total_deadline(self, serve, short_deadline):
        """壓縮主體：urllib3 的解碼器在拿不到輸出時會在同一次 read1 內繼續 recv；同樣必須受剩餘時間約束。"""
        body = gzip.compress(b"[" + b" " * 200_000 + b"]")
        serve(drip(head("200 OK", {"Content-Type": "application/json", "Content-Encoding": "gzip", "Content-Length": str(len(body)),
                                   "Connection": "close"}), _bytes_one_by_one(body)))
        res, elapsed = self._timed()
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT)
        assert elapsed <= TEST_DEADLINE + TOLERANCE, elapsed

    def test_a_body_that_stalls_after_a_prefix_is_cut_by_the_deadline_not_by_the_20s_read_timeout(self, serve, short_deadline):
        def stall(conn, state):
            send(conn, state, head("200 OK", {"Content-Type": "application/json", "Content-Length": "1000", "Connection": "close"}) + b"[")
            state["stop"].wait(DRIP_FOR)
        serve(stall)
        res, elapsed = self._timed()
        assert (res.ok, res.error_code) == (False, c.ERR_TRANSIENT)
        assert elapsed <= TEST_DEADLINE + TOLERANCE, elapsed


class TestRawPathStillReadsNormalBodies:
    """主體改走 `raw.read1(decode_content=True)` 後，正常回應（一般／chunked／gzip）照常成功，且解壓後位元組計入上限。"""

    def _serve_body(self, serve, payload: bytes, headers: dict):
        def ok(conn, state):
            send(conn, state, head("200 OK", dict({"Content-Type": "application/json", "Connection": "close"}, **headers)) + payload)
        serve(ok)

    def test_chunked(self, serve):
        half = len(GOOD_JSON) // 2
        chunks = b"".join(f"{len(p):x}\r\n".encode() + p + b"\r\n" for p in (GOOD_JSON[:half], GOOD_JSON[half:])) + b"0\r\n\r\n"
        self._serve_body(serve, chunks, {"Transfer-Encoding": "chunked"})
        res = fetch_default()
        assert res.ok and res.body == GOOD_JSON

    def test_gzip_is_decoded(self, serve):
        z = gzip.compress(GOOD_JSON)
        self._serve_body(serve, z, {"Content-Encoding": "gzip", "Content-Length": str(len(z))})
        res = fetch_default()
        assert res.ok and res.body == GOOD_JSON

    def test_gzip_bomb_is_counted_after_decompression_and_rejected(self, serve, client_reads):
        z = gzip.compress(b" " * (c.MAX_RESPONSE_BYTES * 4))
        self._serve_body(serve, z, {"Content-Encoding": "gzip", "Content-Length": str(len(z))})
        res = fetch_default()
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED)
        assert client_reads["bytes"] <= len(z) + 4096                  # 壓縮後很小；解壓後超過上限即停

    def test_body_over_the_limit_without_content_length_is_rejected(self, serve):
        self._serve_body(serve, b"[" + b" " * (c.MAX_RESPONSE_BYTES + 10) + b"]", {})
        res = fetch_default()
        assert (res.ok, res.error_code) == (False, c.ERR_REJECTED)


class TestDeadlineSocketFailsClosed:
    def test_unrecognised_urllib3_internals_fail_closed_as_transient(self):
        class Fake:
            _fp = None
        with pytest.raises(c._Fail) as ei:
            c._install_body_deadline(Fake(), time.monotonic() + 5)
        assert ei.value.code == c.ERR_TRANSIENT

    def test_a_urllib3_raw_without_a_reachable_socket_fails_closed_through_read_limited(self, monkeypatch):
        """真網路回應（raw 為 urllib3）一律走有總時限的路徑：取不到 socket → transient，⛔ 退回無總時限的 iter_content。"""
        import io
        import urllib3
        raw = urllib3.HTTPResponse(body=io.BytesIO(b"[]"), preload_content=False)      # 可讀（若退回無總時限的讀法會「成功」），但沒有 socket
        assert raw.read1 and c._is_urllib3_response(raw)

        class Resp:
            def __init__(self):
                self.raw = raw
                self.iterated = 0

            def iter_content(self, chunk_size=1):
                self.iterated += 1
                yield b"[]"
        r = Resp()
        with pytest.raises(c._Fail) as ei:
            c._read_limited(r, time.monotonic() + 5)
        assert ei.value.code == c.ERR_TRANSIENT and r.iterated == 0

    def test_deadline_socket_sets_the_timeout_to_the_remaining_time_before_every_recv(self):
        seen: list = []

        class S:
            def settimeout(self, v):
                seen.append(v)

            def recv_into(self, buf, nbytes=0, flags=0):
                return 0

            def recv(self, n, flags=0):
                return b""

            def fileno(self):
                return 42
        ds = c._DeadlineSocket(S(), time.monotonic() + 3.0)
        ds.recv_into(bytearray(1))
        ds.recv(1)
        assert len(seen) == 2 and all(2.0 < v <= 3.0 for v in seen), seen          # 剩餘時間（< READ_TIMEOUT 20 秒）
        assert ds.fileno() == 42                                                       # 其餘屬性轉給原 socket
        far = c._DeadlineSocket(S(), time.monotonic() + 1000)
        far.recv_into(bytearray(1))
        assert seen[-1] == c.READ_TIMEOUT_SECONDS                                      # 上限仍是 READ_TIMEOUT
        late = c._DeadlineSocket(S(), time.monotonic() - 1)
        with pytest.raises(TimeoutError):
            late.recv_into(bytearray(1))
        near = c._DeadlineSocket(S(), time.monotonic() + c.MIN_RECV_TIMEOUT_SECONDS / 5)
        near.recv(1)
        assert seen[-1] == c.MIN_RECV_TIMEOUT_SECONDS > 0                            # 剩餘極小時給下限正數（timeout 0＝非阻塞，不可）

    def test_injected_transports_without_a_urllib3_raw_keep_the_iter_content_path(self):
        class Resp:
            raw = None

            def iter_content(self, chunk_size=1):
                yield b"[]"
        assert c._read_limited(Resp(), time.monotonic() + 5) == b"[]"


# ═════════════════════ 429 當日停止：真 socket → L1 → L3（注入時鐘） ═════════════════════
def _ok(conn, state):
    send(conn, state, head("200 OK", {"Content-Type": "application/json", "Content-Length": str(len(GOOD_JSON)),
                                       "Connection": "close"}) + GOOD_JSON)


def _ok_ohlc(conn, state):
    send(conn, state, head("200 OK", {"Content-Type": "application/json", "Content-Length": str(len(GOOD_OHLC_JSON)),
                                       "Connection": "close"}) + GOOD_OHLC_JSON)


@pytest.fixture
def clocks(monkeypatch):
    """L1 蓋 `fetched_at` 用的時鐘與 L3 注入的 `now` 同步（否則 L1 讀真實時間，兩邊台北日不一致）。回傳可改寫的 `[now]`。"""
    clock = [datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc)]

    class _L1Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            n = clock[0].astimezone(tz) if tz is not None else clock[0]
            return cls(n.year, n.month, n.day, n.hour, n.minute, n.second, n.microsecond, tzinfo=n.tzinfo)
    monkeypatch.setattr(c, "datetime", _L1Clock)
    return clock


class TestReal429StopsTheTaipeiDay:
    """本機伺服器回真的 `429`（附 10 MB 主體）→ L1 `rejected`（只讀少量）→ L3 同一台北日期內不再連線；換台北日才再連。
    連線次數＝**同一台**本機伺服器實際 accept 到的連線數（QA Y-3：伺服器可多次 accept 並如實計數，多打一次就會被數到）。"""

    @staticmethod
    def _read(svc, MD, state, clock, now):
        from shared.ui2_contract.local_lookup_request import LocalProof
        clock[0] = now
        proof = LocalProof(bind_address="127.0.0.1", headers_present=True, request_host="127.0.0.1", proxy_header_names=())
        return svc.run_official_market_day(MD.MarketDayRequest(op="read", proof=proof), environ={MD.ENV_FLAG_OFFICIAL_MARKET_DAY: "1"},
                                           now=now, state=state, os_name="posix", cwd="/tmp/o1a-fake-cwd", repo_root="/tmp/o1a-fake-repo")

    @staticmethod
    def _settle():
        time.sleep(0.3)                                          # 讓多打的連線（若有）被 accept 並計數

    def test_a_real_429_stops_every_connection_for_the_rest_of_the_taipei_day(self, serve, client_reads, clocks):
        import src.services.official_market_day_service as svc
        from shared.ui2_contract import official_market_day as MD
        from shared.ui2_contract.models import FieldState
        state = svc.MarketDayState()
        srv = serve(big_body_after("429 Too Many Requests", {"Retry-After": "1"}), _ok)
        ohlc_srv = serve(_ok_ohlc, endpoint=md.ENDPOINT_MI_5MINS_HIST)                 # O-1b：第二個端點也指向本機（第二台伺服器；任何真連線都會被 autouse 守衛擋下）
        a = datetime(2026, 12, 2, 15, 0, tzinfo=timezone.utc)                         # 台北 12-02 23:00
        r1 = self._read(svc, MD, state, clocks, a)
        assert r1.vm.state is FieldState.UNAVAILABLE and r1.vm.status_text == "讀取失敗"   # 既有文案，未新增
        self._settle()
        assert srv.state["connections"] == 1 and state.rejected_days == {"2026-12-02"}
        assert client_reads["bytes"] <= SMALL_READ_LIMIT, client_reads["bytes"]
        for minutes, seconds in ((0, 0), (1, 0), (30, 0), (59, 59)):                    # 仍是台北 12-02
            c._DEFAULT_COOLDOWN.clear()                                                 # 模擬 L1 冷卻已過期：擋住上游的只能是 L3 當日停止
            r = self._read(svc, MD, state, clocks, a + timedelta(minutes=minutes, seconds=seconds))
            assert r.vm.state is FieldState.UNAVAILABLE
        self._settle()
        assert srv.state["connections"] == 1, srv.state["connections"]                  # 同一台北日：零新連線（多打會被同一台伺服器數到）
        assert ohlc_srv.state["connections"] == 0                                       # 第一個端點被拒＝沒有收盤＝不發第二個請求；當日兩端點皆停

        c._DEFAULT_COOLDOWN.clear()
        r2 = self._read(svc, MD, state, clocks, datetime(2026, 12, 2, 16, 0, tzinfo=timezone.utc))   # 台北 12-03 00:00（UTC 日期仍是 12-02）
        self._settle()
        assert srv.state["connections"] == 2 and r2.vm.state is FieldState.OK          # 換台北日：允許再試，每端點恰 1 次
        assert ohlc_srv.state["connections"] == 1 and r2.vm.ohlc_state is FieldState.OK

    def test_a_real_429_just_before_taipei_midnight_without_clearing_the_cooldown(self, serve, clocks):
        """QA Y-2（**不**在換日前清 L1 冷卻）：23:59:50 真 429 → 次日 00:00:10 L1 回冷卻複本 → 零新連線、`rejected_days` 不含次日；
        冷卻過期（clear）後，次日恰再連 1 次並成功。"""
        import src.services.official_market_day_service as svc
        from shared.ui2_contract import official_market_day as MD
        from shared.ui2_contract.models import FieldState
        state = svc.MarketDayState()
        srv = serve(big_body_after("429 Too Many Requests"), _ok)
        ohlc_srv = serve(_ok_ohlc, endpoint=md.ENDPOINT_MI_5MINS_HIST)
        a = datetime(2026, 12, 2, 15, 59, 50, tzinfo=timezone.utc)                     # 台北 12-02 23:59:50
        assert self._read(svc, MD, state, clocks, a).vm.state is FieldState.UNAVAILABLE
        self._settle()
        assert srv.state["connections"] == 1 and state.rejected_days == {"2026-12-02"}
        b = datetime(2026, 12, 2, 16, 0, 10, tzinfo=timezone.utc)                      # 台北 12-03 00:00:10；L1 冷卻仍有效（未 clear）
        r = self._read(svc, MD, state, clocks, b)
        self._settle()
        assert r.vm.state is FieldState.UNAVAILABLE and srv.state["connections"] == 1   # 冷卻複本：不打上游
        assert "2026-12-03" not in state.rejected_days, state.rejected_days
        c._DEFAULT_COOLDOWN.clear()                                                     # L1 冷卻過期
        ok = self._read(svc, MD, state, clocks, b + timedelta(minutes=10))
        self._settle()
        assert srv.state["connections"] == 2 and ok.vm.state is FieldState.OK          # 次日再試恰 1 次
        assert ohlc_srv.state["connections"] == 1 and ok.vm.ohlc_state is FieldState.OK   # 開高低收端點：次日同樣恰 1 次（先前被拒的日子它 0 次）
