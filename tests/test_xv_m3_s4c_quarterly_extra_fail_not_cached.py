"""XV-M3-S4c（40·§1.A-3 (a)(b)）：外層 `fetch_quarterly_extra`（TTL_1HOUR）與內層 `get_quarterly_bs_cf`：
抓取失敗（任一 dataset status≠200／例外）不入 st.cache_data＋退避；200＋空、成功照舊快取。回傳值與文案不變。
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pandas as pd
import pytest

import src.data.core.data_loader as DL
import src.data.stock.app_stock_fetchers as AF


def _rows(types, dates=("2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31")):
    return {"status": 200, "data": [{"date": d, "type": t, "origin_name": t, "value": 100 + i}
                                    for i, d in enumerate(dates) for t in types]}


BS_OK = _rows(["Inventories", "CurrentContractLiabilities"])
CF_OK = _rows(["AcquisitionOfPropertyPlantAndEquipment"])
EMPTY = {"status": 200, "data": []}
QUOTA = {"status": 402, "msg": "limit"}


class _Sess:
    """依 dataset 回應；值可為 dict／Exception。計次。"""

    def __init__(self, plan):
        self.plan, self.n = plan, 0

    def get(self, url, params=None, headers=None, timeout=None):
        self.n += 1
        v = self.plan[params["dataset"]]
        if isinstance(v, BaseException):
            raise v
        r = MagicMock()
        r.json.return_value = v
        return r


def _loader():
    ld = DL.StockDataLoader.__new__(DL.StockDataLoader)
    ld.dl = None
    return ld


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(AF._quarterly_extra_fail_cooldown, "seconds", 0.0)
    monkeypatch.setenv("FINMIND_TOKEN", "tok")
    monkeypatch.setattr(DL, "_fetch_url_dl", lambda *a, **k: None, raising=False)
    AF.fetch_quarterly_extra.clear()
    yield
    AF.fetch_quarterly_extra.clear()


def _use(monkeypatch, plan):
    s = _Sess(plan)
    monkeypatch.setattr(DL, "_bps_dl", lambda: s)
    monkeypatch.setattr(AF, "_get_loader", lambda: _loader())
    return s


def _plan(bs, cf):
    return {"TaiwanStockBalanceSheet": bs, "TaiwanStockCashFlowsStatement": cf}


# ───────── 內層旗標 ─────────
@pytest.mark.parametrize("plan,failed", [
    (_plan(BS_OK, CF_OK), False), (_plan(EMPTY, EMPTY), False),
    (_plan(QUOTA, QUOTA), True), (_plan(BS_OK, QUOTA), True), (_plan(RuntimeError("x"), CF_OK), True),
], ids=["ok", "true_empty", "quota_all", "partial", "exception"])
def test_inner_flag(monkeypatch, plan, failed):
    monkeypatch.setattr(DL, "_bps_dl", lambda: _Sess(plan))
    ld = _loader()
    ld.get_quarterly_bs_cf("S4C0")
    assert ld.get_quarterly_bs_cf.last_call_failed() is failed


# ───────── 外層 ─────────
@pytest.mark.parametrize("bad", [_plan(QUOTA, QUOTA), _plan(BS_OK, QUOTA), _plan(RuntimeError("x"), CF_OK)],
                         ids=["quota", "partial", "exception"])
def test_failure_not_cached_then_recovers(monkeypatch, bad):
    s = _use(monkeypatch, bad)
    a = AF.fetch_quarterly_extra(f"F{id(bad)}")
    n1 = s.n
    s.plan = _plan(BS_OK, CF_OK)
    b = AF.fetch_quarterly_extra(f"F{id(bad)}")
    assert s.n > n1                                    # 第二次重抓（未凍結）
    assert b[1] is None and isinstance(b[0], pd.DataFrame) and not b[0].empty


def test_failure_value_unchanged_texts(monkeypatch):
    _use(monkeypatch, _plan(QUOTA, QUOTA))
    assert AF.fetch_quarterly_extra("S4C1") == (None, "S4C1 BS+CF：FinMind 無資料")   # 文案同修前
    _use(monkeypatch, _plan(RuntimeError("down"), CF_OK))
    r = AF.fetch_quarterly_extra("S4C2")
    assert r[0] is None and "down" in r[1]


@pytest.mark.parametrize("plan", [_plan(EMPTY, EMPTY), _plan(BS_OK, CF_OK)], ids=["true_empty", "success"])
def test_deterministic_and_success_still_cached_control(monkeypatch, plan):
    s = _use(monkeypatch, plan)
    AF.fetch_quarterly_extra("S4C3")
    n1 = s.n
    AF.fetch_quarterly_extra("S4C3")
    assert s.n == n1


def test_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(AF._quarterly_extra_fail_cooldown, "seconds", 180.0)
    s = _use(monkeypatch, _plan(QUOTA, QUOTA))
    a = AF.fetch_quarterly_extra("S4C4")
    n1 = s.n
    assert AF.fetch_quarterly_extra("S4C4") == a and s.n == n1      # 冷卻內不重打
    s.plan = _plan(BS_OK, CF_OK)
    AF.fetch_quarterly_extra.clear()                                 # 同清快取與冷卻
    r = AF.fetch_quarterly_extra("S4C4")
    assert s.n > n1 and r[1] is None and not r[0].empty


def test_stale_flag_does_not_mask_or_poison(monkeypatch):
    """同執行緒先有失敗、再來成功：成功呼叫重設旗標，外層仍快取成功值。"""
    s = _use(monkeypatch, _plan(QUOTA, QUOTA))
    AF.fetch_quarterly_extra("S4C5")
    s.plan = _plan(BS_OK, CF_OK)
    AF.fetch_quarterly_extra("S4C6")
    n1 = s.n
    AF.fetch_quarterly_extra("S4C6")
    assert s.n == n1


def test_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    monkeypatch.setattr(AF._quarterly_extra_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}
    okv = (pd.DataFrame({"x": [1]}), None)

    def fake(sid, ver=2):
        st["n"] += 1
        if st["n"] == 1:
            assert AF.fetch_quarterly_extra(sid, ver)[1] is None
            raise AF._CachedFailure((None, "boom"))
        return okv
    monkeypatch.setattr(AF, "_fetch_quarterly_extra_body", fake)
    assert AF.fetch_quarterly_extra("R1") == (None, "boom")
    assert AF.fetch_quarterly_extra("R1")[1] is None and st["n"] == 3


def test_loader_without_flag_behaves_like_before(monkeypatch):
    calls = {"n": 0}

    class Plain:
        def get_quarterly_bs_cf(self, sid):
            calls["n"] += 1
            return None, "plain"
    monkeypatch.setattr(AF, "_get_loader", lambda: Plain())
    assert AF.fetch_quarterly_extra("S4C7") == (None, "plain") == AF.fetch_quarterly_extra("S4C7")
    assert calls["n"] == 1


def test_outer_exception_not_cached_value_unchanged(monkeypatch):
    """本層（loader 取得／呼叫）例外 → 回 (None, str(e))（同修前）、不入快取；恢復後重抓。刪該 raise 變異必紅。"""
    state = {"n": 0}

    class Flaky:
        def get_quarterly_bs_cf(self, sid):
            state["n"] += 1
            if state["n"] == 1:
                raise RuntimeError("loader boom")
            return pd.DataFrame({"x": [1]}), None
    monkeypatch.setattr(AF, "_get_loader", lambda: Flaky())
    assert AF.fetch_quarterly_extra("S4C8") == (None, "loader boom")
    r = AF.fetch_quarterly_extra("S4C8")
    assert r[1] is None and state["n"] == 2
