"""XV-M3-S4d（40·§1.A-3 (a)(b)）：`_fetch_financial_statements_cached`（TTL_1HOUR）有 dataset 抓取失敗
（例外／status≠200，結果帶 `_FETCH_FAILED_KEY`）時不入 st.cache_data＋退避；旗標照帶、公開回傳值不變。
確定性（全 200、含「200＋空」＝真的沒有）與成功照舊快取。
"""
from __future__ import annotations

import pytest
import requests

import src.data.core.financial_statements_fetcher as FFS

_IS = FFS.DATASET_INCOME_STATEMENT
_BS, _CF = "TaiwanStockBalanceSheet", "TaiwanStockCashFlowsStatement"
_D = "2026-06-30"
_BS_ROWS = [{"date": _D, "type": t, "value": v} for t, v in (
    ("TotalAssets", 1000), ("TotalLiabilities", 400), ("CashAndCashEquivalents", 200),
    ("Equity", 600), ("CurrentAssets", 500), ("CurrentLiabilities", 200))]
_CF_ROWS = [{"date": _D, "type": "CashFlowsFromOperatingActivities", "value": 50}]
_IS_ROWS = [{"date": _D, "type": t, "value": v} for t, v in (
    ("Revenue", 500), ("GrossProfit", 200), ("OperatingIncome", 100), ("IncomeAfterTaxes", 80))]


def _ok(rows):
    return {"status": 200, "data": rows}


_QUOTA = {"status": 402, "msg": "limit"}
_ALL_OK = {_BS: _ok(_BS_ROWS), _CF: _ok(_CF_ROWS), _IS: _ok(_IS_ROWS)}
_NONE = {_BS: _ok([]), _CF: _ok([]), _IS: _ok([])}
_ALL_DOWN = {_BS: ConnectionError("down"), _CF: ConnectionError("down"), _IS: ConnectionError("down")}
_IS_FAIL = {_BS: _ok(_BS_ROWS), _CF: _ok(_CF_ROWS), _IS: _QUOTA}
_IS_NONE = {_BS: _ok(_BS_ROWS), _CF: _ok(_CF_ROWS), _IS: _ok([])}


class _Resp:
    def __init__(self, j):
        self._j = j

    def json(self):
        return self._j


@pytest.fixture
def fm(monkeypatch):
    import yfinance
    monkeypatch.setattr(yfinance, "Ticker", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no yf")))
    state = {"plan": {}, "calls": 0}

    def _get(url, params=None, headers=None, timeout=None):
        state["calls"] += 1
        v = state["plan"][params["dataset"]]
        if isinstance(v, Exception):
            raise v
        return _Resp(v)
    monkeypatch.setattr(requests, "get", _get)
    monkeypatch.setattr(FFS._fin_stmt_fail_cooldown, "seconds", 0.0)
    FFS._fetch_financial_statements_cached.clear()

    def _set(plan):
        state["plan"] = plan
    _set.state = state
    yield _set
    FFS._fetch_financial_statements_cached.clear()


@pytest.mark.parametrize("bad", [_ALL_DOWN, {_BS: _QUOTA, _CF: _QUOTA, _IS: _QUOTA}, _IS_FAIL],
                         ids=["down", "quota", "partial_is"])
def test_failure_not_cached_then_recovers(fm, bad):
    fm(bad)
    a = FFS.fetch_financial_statements("S4D1", "tok")
    n1 = fm.state["calls"]
    fm(_ALL_OK)
    b = FFS.fetch_financial_statements("S4D1", "tok")
    assert fm.state["calls"] > n1                      # 第二次重抓（未凍結）
    assert "error" not in b and b.get("總資產(千)") == 1000
    assert a != b


def test_failure_flag_preserved_and_public_value_unchanged(fm):
    fm(_IS_FAIL)
    f: dict = {}
    out = FFS.fetch_financial_statements("S4D2", "tok", failed=f)
    assert set(f) == {_IS} and FFS._FETCH_FAILED_KEY not in out
    f2: dict = {}
    FFS.fetch_financial_statements("S4D2", "tok", failed=f2)     # 冷卻 0 → 重抓，旗標仍在
    assert set(f2) == {_IS}


@pytest.mark.parametrize("plan", [_NONE, _IS_NONE, _ALL_OK], ids=["none", "is_none", "ok"])
def test_deterministic_and_success_still_cached_control(fm, plan):
    fm(plan)
    FFS.fetch_financial_statements("S4D3", "tok")
    n1 = fm.state["calls"]
    FFS.fetch_financial_statements("S4D3", "tok")
    assert fm.state["calls"] == n1                      # 第二次吃快取


def test_cooldown_blocks_refetch_and_clear(fm, monkeypatch):
    monkeypatch.setattr(FFS._fin_stmt_fail_cooldown, "seconds", 180.0)
    fm(_IS_FAIL)
    FFS.fetch_financial_statements("S4D4", "tok")
    n1 = fm.state["calls"]
    f: dict = {}
    FFS.fetch_financial_statements("S4D4", "tok", failed=f)
    assert fm.state["calls"] == n1 and set(f) == {_IS}   # 冷卻內不重打、旗標照帶
    fm(_ALL_OK)
    FFS._fetch_financial_statements_cached.clear()          # 同清快取與冷卻 → 立刻重抓
    f3: dict = {}
    out = FFS.fetch_financial_statements("S4D4", "tok", failed=f3)
    assert fm.state["calls"] > n1                            # 真的重打上游（冷卻已清）
    assert f3 == {} and out.get("總資產(千)") == 1000        # 無失敗旗標、取得完整真值


def test_cooldown_key_uses_token_hash_not_plaintext(fm, monkeypatch):
    monkeypatch.setattr(FFS._fin_stmt_fail_cooldown, "seconds", 180.0)
    fm(_ALL_DOWN)
    FFS.fetch_financial_statements("S4D5", "SECRET-TOKEN-XYZ")
    assert "SECRET-TOKEN-XYZ" not in repr(vars(FFS._fin_stmt_fail_cooldown))


def test_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(FFS._fin_stmt_fail_cooldown, "seconds", 180.0)
    FFS._fetch_financial_statements_cached.clear()
    st = {"n": 0}
    okv = {"總資產(千)": 1}

    def fake(sid, token=""):
        st["n"] += 1
        if st["n"] == 1:
            assert FFS._fetch_financial_statements_cached(sid, token) == okv
            raise FFS._CachedFailure({"error": "x", FFS._FETCH_FAILED_KEY: {"d": "f"}})
        return okv
    monkeypatch.setattr(FFS, "_fetch_financial_statements_body", fake)
    assert FFS._fetch_financial_statements_cached("R1", "t")["error"] == "x"
    assert FFS._fetch_financial_statements_cached("R1", "t") == okv and st["n"] == 3
    FFS._fetch_financial_statements_cached.clear()
