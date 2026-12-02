"""tests/test_stock_latest_ohlcv_strict.py — `fetch_stock_latest_ohlcv(strict=True)` 對映（R23.135 授權 A）。

⛔ 全離線：假 `finmind_get` 或「真 `finmind_get`＋假 Session 工廠」；autouse 封鎖 socket 並在結束時斷言 0 次連線嘗試。
資料列皆為**合成**（數字自創，非真實行情）。
"""
from __future__ import annotations

import socket
from datetime import date, datetime, timezone

import pandas as pd
import pytest

from src.data.core import finmind_client as fc
from src.data.stock import stock_latest_ohlcv as mod
from src.data.stock.stock_latest_ohlcv import (
    ERR_FETCH_REFUSED, ERR_FETCH_REJECTED, ERR_FETCH_TRANSIENT, ERR_NO_DATA, STATE_FETCH_FAILED, STATE_NO_DATA,
    STATE_OK, fetch_stock_latest_ohlcv,
)

TODAY = date(2026, 11, 27)
NOW = datetime(2026, 11, 27, 8, 30, tzinfo=timezone.utc)
SECRET = "TOKEN-SENTINEL-2e8d51c0"


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    attempts: list[str] = []

    def _boom(name):
        def f(*a, **k):
            attempts.append(name)
            raise AssertionError("真連網被封鎖")
        return f
    monkeypatch.setattr(socket.socket, "connect", _boom("connect"))
    monkeypatch.setattr(socket, "create_connection", _boom("create_connection"))
    monkeypatch.setattr(socket, "getaddrinfo", _boom("getaddrinfo"))
    yield
    assert attempts == []


def _row(d="2026-11-25", o=100.0, h=105.0, lo=99.0, c=104.0, v=2000, sid="0050"):   # 合成資料
    return {"date": d, "stock_id": sid, "Trading_Volume": v, "open": o, "max": h, "min": lo, "close": c}


class Fake:
    """假 finmind_get（簽名刻意與**改動前**相同：沒有 strict 參數 → 證明預設路徑呼叫形狀不變）。"""

    def __init__(self, df=None, failed_entries=()):
        self.df, self.failed_entries, self.calls = (df if df is not None else pd.DataFrame()), failed_entries, []

    def __call__(self, dataset, *, data_id=None, start_date=None, end_date=None, token="", timeout=20, retries=1,
                 failed=None):
        self.calls.append(dict(dataset=dataset, token=token, timeout=timeout, retries=retries))
        if failed is not None:
            failed.extend(self.failed_entries)
        return self.df


class FakeStrict(Fake):
    def __call__(self, dataset, *, data_id=None, start_date=None, end_date=None, token="", timeout=20, retries=1,
                 failed=None, strict=False):
        self.calls.append(dict(dataset=dataset, token=token, timeout=timeout, retries=retries, strict=strict))
        if failed is not None:
            failed.extend(self.failed_entries)
        return self.df


def _run(monkeypatch, fake, **kw):
    monkeypatch.setattr(mod, "finmind_get", fake)
    return fetch_stock_latest_ohlcv("0050", today=TODAY, now=NOW, **kw)


class TestStrictFlagPlumbing:
    def test_default_does_not_pass_strict_at_all(self, monkeypatch):
        f = Fake(pd.DataFrame([_row()]))
        r = _run(monkeypatch, f, token=SECRET)           # Fake 沒有 strict 參數：若多傳會 TypeError→FETCH_FAILED
        assert r.state == STATE_OK and "strict" not in f.calls[0]

    def test_strict_true_is_forwarded(self, monkeypatch):
        f = FakeStrict(pd.DataFrame([_row()]))
        r = _run(monkeypatch, f, token=SECRET, strict=True)
        assert r.state == STATE_OK and f.calls[0]["strict"] is True and f.calls[0]["retries"] == 1

    def test_strict_param_default_false_keyword_only(self):
        import inspect
        p = inspect.signature(fetch_stock_latest_ohlcv).parameters["strict"]
        assert p.default is False and p.kind is inspect.Parameter.KEYWORD_ONLY


class TestErrorMapping:
    @pytest.mark.parametrize("entries,code", [
        ([fc.FINMIND_STRICT_REJECTED], ERR_FETCH_REJECTED),
        ([fc.FINMIND_STRICT_REFUSED], ERR_FETCH_REFUSED),
        ([fc.FINMIND_STRICT_TRANSIENT], ERR_FETCH_TRANSIENT),
        (["something-unknown"], ERR_FETCH_TRANSIENT),
        ([fc.FINMIND_STRICT_TRANSIENT, fc.FINMIND_STRICT_REJECTED], ERR_FETCH_REJECTED),
        ([fc.FINMIND_STRICT_REFUSED, fc.FINMIND_STRICT_TRANSIENT], ERR_FETCH_REFUSED),
    ])
    def test_strict_mapping(self, monkeypatch, entries, code):
        r = _run(monkeypatch, FakeStrict(failed_entries=entries), token=SECRET, strict=True)
        assert r.state == STATE_FETCH_FAILED and r.error_code == code
        assert r.rows == () and r.latest is None and r.as_of is None and r.n_rows == 0

    def test_default_path_never_remaps(self, monkeypatch):
        # 預設路徑：即使 failed 內剛好有這些字串，也一律 transient（行為與改動前相同）
        for e in (fc.FINMIND_STRICT_REJECTED, fc.FINMIND_STRICT_REFUSED):
            r = _run(monkeypatch, Fake(failed_entries=[e]), token=SECRET)
            assert r.state == STATE_FETCH_FAILED and r.error_code == ERR_FETCH_TRANSIENT

    def test_strict_empty_without_failure_is_no_data(self, monkeypatch):
        r = _run(monkeypatch, FakeStrict(), token=SECRET, strict=True)
        assert r.state == STATE_NO_DATA and r.error_code == ERR_NO_DATA

    def test_new_codes_are_distinct_fixed_strings(self):
        assert (ERR_FETCH_REJECTED, ERR_FETCH_REFUSED) == ("fetch_rejected", "fetch_refused")
        assert len({ERR_FETCH_REJECTED, ERR_FETCH_REFUSED, ERR_FETCH_TRANSIENT, ERR_NO_DATA}) == 4

    def test_token_not_in_result(self, monkeypatch):
        for ents in ([fc.FINMIND_STRICT_REJECTED], [fc.FINMIND_STRICT_REFUSED], [fc.FINMIND_STRICT_TRANSIENT], []):
            r = _run(monkeypatch, FakeStrict(failed_entries=ents), token=SECRET, strict=True)
            assert SECRET not in repr(r)
            assert r.authenticated is True


class TestThroughRealStrictClient:
    """真 `finmind_get(strict=True)`＋假 Session 工廠：L1 兩層串起來的端到端（無網路）。"""

    class _S:
        def __init__(self, resp=None, exc=None):
            self.resp, self.exc, self.calls = resp, exc, 0

        def get(self, url, **kw):
            self.calls += 1
            if self.exc is not None:
                raise self.exc
            return self.resp

        def close(self):
            pass

    class _Resp:
        def __init__(self, payload, code=200):
            self.payload, self.status_code = payload, code

        def json(self):
            return self.payload

    def _install(self, monkeypatch, resp=None, exc=None):
        made = []

        def _make():
            s = self._S(resp, exc)
            made.append(s)
            return s
        monkeypatch.setattr(fc, "_new_strict_session", _make)
        return made

    def _go(self, token=SECRET):
        return fetch_stock_latest_ohlcv("0050", token=token, today=TODAY, now=NOW, strict=True)

    def test_ok(self, monkeypatch):
        self._install(monkeypatch, self._Resp({"status": 200, "data": [_row("2026-11-24"), _row("2026-11-25")]}))
        r = self._go()
        assert r.state == STATE_OK and r.n_rows == 2 and r.fetched_at == NOW and SECRET not in repr(r)

    def test_empty_list_is_no_data(self, monkeypatch):
        self._install(monkeypatch, self._Resp({"status": 200, "data": []}))
        assert self._go().state == STATE_NO_DATA

    @pytest.mark.parametrize("resp,exc,code", [
        (_Resp({"status": 401, "msg": "x"}, 401), None, ERR_FETCH_REJECTED),
        (_Resp({"status": 422, "msg": "x"}, 422), None, ERR_FETCH_REJECTED),
        (_Resp({"status": 200, "data": [{"a": 1}]}, 302), None, ERR_FETCH_REJECTED),
        (_Resp({"status": 200}), None, ERR_FETCH_REJECTED),
        (_Resp({"status": 402}, 402), None, ERR_FETCH_TRANSIENT),
        (_Resp({"status": 200, "data": []}, 503), None, ERR_FETCH_TRANSIENT),
        (None, RuntimeError("x"), ERR_FETCH_TRANSIENT),
    ])
    def test_failures_are_not_no_data(self, monkeypatch, resp, exc, code):
        self._install(monkeypatch, resp, exc)
        r = self._go()
        assert r.state == STATE_FETCH_FAILED and r.error_code == code

    @pytest.mark.parametrize("token", ["", "   ", None])
    def test_missing_token_never_sends(self, monkeypatch, token):
        made = self._install(monkeypatch, self._Resp({"status": 200, "data": [_row()]}))
        r = fetch_stock_latest_ohlcv("0050", token=token, today=TODAY, now=NOW, strict=True)
        assert r.state == STATE_FETCH_FAILED and r.error_code == ERR_FETCH_REFUSED and made == []
        assert r.authenticated is False


class TestFailureLogLabelsMatchReality:
    """R23.138：嚴格分支對 rejected／refused 的日誌標籤不得再寫「transient」；預設路徑日誌逐字不變；日誌只含固定短碼（不含 token／遠端文字）。"""

    @pytest.mark.parametrize("entries,code", [
        ([fc.FINMIND_STRICT_REJECTED], ERR_FETCH_REJECTED),
        ([fc.FINMIND_STRICT_REFUSED], ERR_FETCH_REFUSED),
        ([fc.FINMIND_STRICT_TRANSIENT], ERR_FETCH_TRANSIENT),
    ])
    def test_strict_branch_logs_the_actual_fixed_short_code(self, monkeypatch, caplog, entries, code):
        caplog.set_level("DEBUG")
        r = _run(monkeypatch, FakeStrict(failed_entries=entries), token=SECRET, strict=True)
        assert r.error_code == code
        lines = [rec.getMessage() for rec in caplog.records if rec.name == mod.__name__]
        assert lines == [f"stock_latest_ohlcv strict fetch failure: {code}"]
        if code != ERR_FETCH_TRANSIENT:
            assert "transient" not in lines[0]                 # 對 rejected／refused 寫 transient＝標籤不實（本批修正點）
        assert SECRET not in caplog.text

    def test_default_path_log_line_is_byte_identical_to_before(self, monkeypatch, caplog):
        caplog.set_level("DEBUG")
        for e in (fc.FINMIND_STRICT_REJECTED, fc.FINMIND_STRICT_REFUSED, fc.FINMIND_STRICT_TRANSIENT):
            caplog.clear()
            _run(monkeypatch, Fake(failed_entries=[e]), token=SECRET)
            lines = [rec.getMessage() for rec in caplog.records if rec.name == mod.__name__]
            assert lines == ["stock_latest_ohlcv transient fetch failure (n=1)"]

    def test_strict_success_and_no_data_log_nothing(self, monkeypatch, caplog):
        caplog.set_level("DEBUG")
        _run(monkeypatch, FakeStrict(pd.DataFrame([_row()])), token=SECRET, strict=True)
        _run(monkeypatch, FakeStrict(), token=SECRET, strict=True)
        assert [rec for rec in caplog.records if rec.name == mod.__name__] == []
