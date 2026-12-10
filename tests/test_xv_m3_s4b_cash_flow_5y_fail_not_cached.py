"""XV-M3-S4b（40·§1.A-3 (a)(b)）：`fetch_5_years_cash_flow`（TTL_7DAY）抓取失敗不入 st.cache_data＋退避冷卻。

失敗＝FinMind JSON status≠200／連線或解析例外 → 回原 `status="error"` 結果（值不變）、不快取、冷卻期內不重打；
確定性（status=200＋空 data、insufficient_data、ok）照舊快取。冷卻鍵含 token 雜湊、不存明文。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW


def _rows(years=(2021, 2022, 2023, 2024, 2025)):
    out = []
    for y in years:
        d = f"{y}-12-31"
        out += [
            {"date": d, "type": "CashFlowsFromOperatingActivities", "origin_name": "營業活動之淨現金流入（流出）", "value": 1000},
            {"date": d, "type": "AcquisitionOfPropertyPlantAndEquipment", "origin_name": "取得不動產、廠房及設備", "value": -200},
            {"date": d, "type": "CashDividendsPaid", "origin_name": "發放現金股利", "value": -100},
        ]
    return {"status": 200, "data": out}


def _bs_default():
    """資產負債表（Q31 (ii) 存貨餘額另取 TaiwanStockBalanceSheet）：年末有列、無存貨科目＝無存貨（=0）。"""
    return {"status": 200, "data": [{"date": f"{y}-12-31", "type": "TotalAssets", "origin_name": "資產總額", "value": 1000}
                                    for y in range(2015, 2031)]}


class _Sess:
    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def get(self, *a, **k):
        if (k.get("params") or {}).get("dataset") == "TaiwanStockBalanceSheet":
            # 📌 存貨餘額（Q31）走另一資料集：不計入本檔斷言的「現金流量抓取次數 n」，也不佔用 items 序列
            _b = MagicMock()
            _b.json.return_value = _bs_default()
            return _b
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        r = MagicMock()
        if isinstance(it, Exception):
            r.json.side_effect = it
        else:
            r.json.return_value = it
        return r


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


def _call(sess, sid="2330", n=2, token="t"):
    with patch.object(TW, "build_proxy_session", lambda: sess):
        return [TW.fetch_5_years_cash_flow(sid, token) for _ in range(n)]


@pytest.mark.parametrize("bad", [{"status": 402, "msg": "quota"}, {"status": 429}, {"msg": "no status"},
                                 RuntimeError("down"), ValueError("bad json")], ids=["402", "429", "nostatus", "exc", "badjson"])
def test_failure_not_cached_then_recovers(bad):
    s = _Sess(bad, _rows())
    a, b = _call(s, sid=f"F{id(bad)}")
    assert a["status"] == "error" and a["ratio"] is None
    assert b["status"] == "ok" and b["ratio"] is not None and s.n == 2


def test_failure_value_unchanged_label_texts():
    a = _call(_Sess({"status": 402}), "L1", n=1)[0]
    assert a == {"status": "error", "ratio": None, "label": "FinMind status=402", "years": 0, "ocf_5y": 0,
                 "capex_5y": 0, "inv_inc_5y": 0, "div_5y": 0, "denom_5y": 0}
    b = _call(_Sess(RuntimeError("down")), "L2", n=1)[0]
    assert b["label"] == "例外:RuntimeError:down" and b["status"] == "error"


def test_true_empty_status200_still_cached_control():
    s = _Sess({"status": 200, "data": []}, _rows())
    a, b = _call(s, "E1")
    assert a == b and a["label"] == "FinMind status=200" and s.n == 1


def test_insufficient_data_still_cached_control():
    s = _Sess(_rows(years=(2024, 2025)), _rows())
    a, b = _call(s, "I1")
    assert a == b and a["status"] == "insufficient_data" and s.n == 1


def test_success_cached_control():
    s = _Sess(_rows(), {"status": 402})
    a, b = _call(s, "S1")
    assert a == b and a["status"] == "ok" and a["ratio"] == round(5000 / 1500 * 100, 1) and s.n == 1


def test_cooldown_blocks_refetch_and_clear(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 180.0)
    s = _Sess({"status": 429}, _rows())
    a, b = _call(s, "C1")
    assert a == b and a["status"] == "error" and s.n == 1
    TW.fetch_5_years_cash_flow.clear()
    assert _call(s, "C1", n=1)[0]["status"] == "ok"


def test_cooldown_key_uses_token_hash_not_plaintext(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 180.0)
    _call(_Sess({"status": 402}), "K1", n=1, token="SECRET-TOKEN-XYZ")
    assert "SECRET-TOKEN-XYZ" not in repr(vars(TW._cash_flow_5y_fail_cooldown))


def test_real_wrapper_success_bumps_generation_race_guard(monkeypatch):
    """失敗途中同鍵巢狀呼叫經真 wrapper 成功 → success() 世代 +1。刪 success() 變異必紅。"""
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 180.0)
    st = {"n": 0}
    okv = {"status": "ok", "ratio": 1.0}

    def fake(code, token=""):
        st["n"] += 1
        if st["n"] == 1:
            assert TW.fetch_5_years_cash_flow(code, token) == okv
            raise TW._CachedFailure({"status": "error"})
        return okv
    monkeypatch.setattr(TW, "_fetch_5_years_cash_flow_body", fake)
    assert TW.fetch_5_years_cash_flow("R1", "t") == {"status": "error"}
    assert TW.fetch_5_years_cash_flow("R1", "t") == okv and st["n"] == 3
