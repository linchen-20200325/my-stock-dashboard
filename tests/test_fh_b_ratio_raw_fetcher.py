"""B 嚴格 >100（本人 2026-12-10 裁示）— 抓取層：`fetch_5_years_cash_flow` 的 `ratio_raw` 必為**未捨入**原值，
99.995／100.004 不得因四捨五入跨過 100（D1 SHOULD-1：把 ratio_raw 改成捨入值時此檔必須 red）。離線、合成 FinMind 回應。"""
from __future__ import annotations

from unittest.mock import patch

import pytest

import src.data.stock.tw_stock_data_fetcher as TW
import src.services.financial_health_engine as F
from tests.test_dh_fin_health_cf_s1_missing import BASE
from tests.test_xv_m3_s4b_cash_flow_5y_fail_not_cached import _Sess


def _resp(ocf_per_year: float):
    """5 年；每年 capex 24000＋股利 16000（分母合計 200000），OCF 依參數。"""
    out = []
    for y in (2021, 2022, 2023, 2024, 2025):
        d = f"{y}-12-31"
        out += [
            {"date": d, "type": "CashFlowsFromOperatingActivities", "origin_name": "營業活動之淨現金流入（流出）", "value": ocf_per_year},
            {"date": d, "type": "AcquisitionOfPropertyPlantAndEquipment", "origin_name": "取得不動產、廠房及設備", "value": -24000},
            {"date": d, "type": "CashDividendsPaid", "origin_name": "發放現金股利", "value": -16000},
        ]
    return {"status": 200, "data": out}


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    monkeypatch.setattr(TW._cash_flow_5y_fail_cooldown, "seconds", 0.0)
    TW.fetch_5_years_cash_flow.clear()
    yield
    TW.fetch_5_years_cash_flow.clear()


def _fetch(ocf_per_year, sid):
    with patch.object(TW, "build_proxy_session", lambda: _Sess(_resp(ocf_per_year))):
        return TW.fetch_5_years_cash_flow(sid, "t")


@pytest.mark.parametrize("ocf,raw,disp,exp", [
    (39998.0, 99.995, 100.0, "Fail"),     # 5×39998/200000×100 = 99.995 → 顯示 100.0（四捨五入跨線），原值 < 100
    (40001.6, 100.004, 100.0, "Pass"),   # 100.004 → 顯示 100.0，原值 > 100
    (40000.0, 100.0, 100.0, "Fail"),      # 恰等於 → 嚴格 > → Fail
])
def test_fetcher_ratio_raw_is_unrounded_and_engine_uses_it(ocf, raw, disp, exp):
    r = _fetch(ocf, f"R{ocf}")
    assert r["status"] == "ok"
    assert r["ratio"] == disp                                  # 顯示值：四捨五入至 0.1
    assert r["ratio_raw"] == pytest.approx(raw, abs=1e-9)      # 原值：不得捨入
    if raw != 100.0:
        assert r["ratio_raw"] != r["ratio"]                    # 捨入版（ratio_raw==ratio）必 red
    fd = {**BASE, "流動負債(千)": 200_000, "現金股利(千)": 0, "b_item_5y": r}
    assert F.analyze_financial_health("", "9", fd)["survival_module"]["Rule_100_100_10"]["Status"] == exp
