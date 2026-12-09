"""XV-M3-S4a（40·§1.A-3 (a)(b)）：`fetch_share_capital`（TTL_1DAY）抓取失敗不入 st.cache_data＋退避冷卻。

失敗＝HTTP≠200／FinMind JSON status≠200／例外 → 回 0.0（值不變）、不快取、冷卻期內不重打；
確定性（HTTP200＋空 data、無股本列）＝0.0 照舊快取；成功值照舊快取。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import src.data.stock.share_capital_fetcher as SC
from shared.fetch_monitor import get_monitor_registry

OK_ROWS = {"status": 200, "data": [
    {"date": "2026-03-31", "type": "CommonStock", "origin_name": "普通股股本", "value": "26,000,000,000"}]}


class _Req:
    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def get(self, *a, **k):
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        code, js = it
        r = MagicMock()
        r.status_code = code
        if isinstance(js, BaseException):
            r.json.side_effect = js
        else:
            r.json.return_value = js
        return r


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(SC._share_capital_fail_cooldown, "seconds", 0.0)
    SC.fetch_share_capital.clear()
    yield
    SC.fetch_share_capital.clear()


def _call(req, sid="2330", n=2):
    with patch("requests.get", req.get):
        return [SC.fetch_share_capital(sid) for _ in range(n)]


@pytest.mark.parametrize("bad", [(500, {}), (429, {"status": 429}), (200, {"status": 402, "data": []}),
                                 (200, ValueError("bad json")), RuntimeError("down"), (200, [1, 2])],
                         ids=["http500", "http429", "json402", "badjson", "exception", "notdict"])
def test_failure_returns_zero_not_cached_then_recovers(bad):
    req = _Req(bad, (200, OK_ROWS))
    a, b = _call(req, sid=f"F{id(bad)}")
    assert a == 0.0 and b == 26_000_000_000.0 and req.n == 2


def test_true_empty_still_cached_control():
    req = _Req((200, {"status": 200, "data": []}), (200, OK_ROWS))
    a, b = _call(req, "E1")
    assert a == b == 0.0 and req.n == 1


def test_no_common_stock_row_cached_control():
    rows = {"status": 200, "data": [{"date": "2026-03-31", "type": "Cash", "origin_name": "現金", "value": 5}]}
    req = _Req((200, rows), (200, OK_ROWS))
    a, b = _call(req, "E2")
    assert a == b == 0.0 and req.n == 1


def test_success_cached_control():
    req = _Req((200, OK_ROWS), (200, {"status": 200, "data": []}))
    a, b = _call(req, "S1")
    assert a == b == 26_000_000_000.0 and req.n == 1


def test_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(SC._share_capital_fail_cooldown, "seconds", 180.0)
    req = _Req((500, {}), (200, OK_ROWS))
    a, b = _call(req, "C1")
    assert a == b == 0.0 and req.n == 1
    SC.fetch_share_capital.clear()
    assert _call(req, "C1", n=1)[0] == 26_000_000_000.0


def test_return_type_float_on_failure():
    r = _call(_Req((500, {})), "T1", n=1)[0]
    assert isinstance(r, float) and r == 0.0


def test_monitor_records_failed_on_failure_ok_on_success():
    _call(_Req((500, {})), "M1", n=1)
    assert get_monitor_registry()["fetch_share_capital"]["last_status"] == "failed"
    SC.fetch_share_capital.clear()
    _call(_Req((200, OK_ROWS)), "M2", n=1)
    assert get_monitor_registry()["fetch_share_capital"]["last_status"] == "ok"


def test_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    """失敗途中同鍵巢狀呼叫經真 wrapper 成功 → success() 世代 +1 → 外層失敗不得留紀錄。刪 success() 變異必紅。"""
    monkeypatch.setattr(SC._share_capital_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}

    def fake(sid):
        st["n"] += 1
        if st["n"] == 1:
            assert SC.fetch_share_capital(sid) == 5.0
            raise SC._CachedFailure(0.0)
        return 5.0
    monkeypatch.setattr(SC, "_fetch_share_capital_body", fake)
    assert SC.fetch_share_capital("R1") == 0.0
    assert SC.fetch_share_capital("R1") == 5.0 and st["n"] == 3
