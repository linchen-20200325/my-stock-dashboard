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
from datetime import datetime, timezone

import pytest

from shared.fail_cooldown import FailCooldown
from src.data.stock import twse_market_day as md
from src.data.stock import twse_openapi_client as c

NOW = datetime(2026, 12, 3, 8, 0, tzinfo=timezone.utc)
TEN_MB = 10 * 1024 * 1024
#: 「合理小量」上限：狀態行＋標頭＋http.client 緩衝一次填入的量（實測遠小於此）；未修正時 3xx 會讀滿 10 MB。
SMALL_READ_LIMIT = 256 * 1024
GOOD_JSON = b'[{"Date":"1151202","TradeVolume":"1","TradeValue":"2","Transaction":"3","TAIEX":"21000.50","Change":"-1.00"}]'


# ───────────────────────── 本機伺服器（單次連線）─────────────────────────
class OneShotServer:
    """在 127.0.0.1 隨機埠接受**一個**連線：讀完請求標頭後呼叫 `behaviour(conn, state)`；送不出去（對方已關）即結束。"""

    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(4)
        self.port = self.sock.getsockname()[1]
        self.state = {"sent": 0, "connections": 0, "request": b"", "stop": threading.Event()}
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1/exchangeReport/FMTQIK"

    def _run(self):
        self.sock.settimeout(30)
        try:
            conn, _ = self.sock.accept()
        except OSError:
            return
        self.state["connections"] += 1
        conn.settimeout(30)
        try:
            buf = b""
            while b"\r\n\r\n" not in buf:
                part = conn.recv(4096)
                if not part:
                    return
                buf += part
            self.state["request"] = buf
            self.behaviour(conn, self.state)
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

    def _start(behaviour, endpoint=md.ENDPOINT_FMTQIK):
        srv = OneShotServer(behaviour)
        servers.append(srv)
        monkeypatch.setitem(c.ALLOWED_URLS, endpoint, srv.url)        # 只在本測試內指向本機；其餘全走 production 預設路徑
        return srv
    yield _start
    for s in servers:
        s.close()


def fetch_default(endpoint=md.ENDPOINT_FMTQIK):
    return c.fetch_endpoint(endpoint, now_utc=NOW, cooldown=FailCooldown())


# ═════════════════════ Y2：非 200 回應的主體一個位元組都不讀 ═════════════════════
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
        for status, code in ((302, c.ERR_REJECTED), (404, c.ERR_REJECTED), (503, c.ERR_TRANSIENT), ("200", c.ERR_REJECTED),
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
