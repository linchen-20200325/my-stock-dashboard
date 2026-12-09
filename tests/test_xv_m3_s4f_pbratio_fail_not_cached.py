"""XV-M3-S4f（40·§1.A-3 (a)）：`_fetch_pbratio_from_twse`（L5，TTL_1DAY）在 TWSE 全市場表抓取失敗時不得把 0.0 凍結 1 天。

修在 L1：`_twse_official_pbratio` 遇全市場表為空（＝`fetch_twse_yield_pe` 失敗／退避中；成功必非空）→ 拋
`_YieldPeFetchError`；L5 快取本體轉拋 `_CachedFailure(0.0)`、對外回 0.0（值不變）、不入快取。
查無此股／越界／缺代碼欄＝確定性（None→0.0），照舊快取。UI 層不加冷卻（L1 自帶 180s 退避）。
"""
from __future__ import annotations

from unittest.mock import patch

import pandas as pd
import pytest

import src.data.stock.yield_pe_fetcher as YP
from src.ui.tabs.stock_sections import section_357_valuation as SEC

_L1 = "src.data.stock.yield_pe_fetcher.fetch_twse_yield_pe"
OK_DF = pd.DataFrame({"代碼": ["2330"], "名稱": ["台積電"], "股價淨值比": [5.5]})


@pytest.fixture(autouse=True)
def _fresh():
    SEC._fetch_pbratio_from_twse.clear()
    yield
    SEC._fetch_pbratio_from_twse.clear()


class _Seq:
    def __init__(self, *dfs):
        self.dfs, self.n = list(dfs), 0

    def __call__(self):
        d = self.dfs[min(self.n, len(self.dfs) - 1)]
        self.n += 1
        return d


# ───────── L1 ─────────
@pytest.mark.parametrize("bad", [pd.DataFrame(), None], ids=["empty", "none"])
def test_l1_empty_table_raises(bad):
    with patch(_L1, return_value=bad):
        with pytest.raises(YP._YieldPeFetchError):
            YP._twse_official_pbratio("2330")


@pytest.mark.parametrize("df,want", [
    (OK_DF, 5.5),
    (pd.DataFrame({"代碼": ["1101"], "股價淨值比": [1.0]}), None),          # 查無此股
    (pd.DataFrame({"代碼": ["2330"], "股價淨值比": [500.0]}), None),         # 越界
    (pd.DataFrame({"名稱": ["x"]}), None),                                    # 缺代碼欄（結構）
])
def test_l1_deterministic_values(df, want):
    with patch(_L1, return_value=df):
        assert YP._twse_official_pbratio("2330") == want


def test_get_pb_ratio_still_falls_back_when_table_fails(monkeypatch):
    monkeypatch.setattr("src.data.core.fetch_bps", lambda sid: 20.0)
    with patch(_L1, return_value=pd.DataFrame()):
        out = YP.get_pb_ratio("2330", 40.0)
    assert out["pb"] == pytest.approx(2.0) and "TWSE" not in out["source"].split(":")[0]


# ───────── L5 ─────────
def test_failure_returns_zero_not_cached_then_recovers():
    seq = _Seq(pd.DataFrame(), OK_DF)
    with patch(_L1, seq):
        a = SEC._fetch_pbratio_from_twse("2330")
        b = SEC._fetch_pbratio_from_twse("2330")
    assert a == 0.0 and b == pytest.approx(5.5) and seq.n == 2


@pytest.mark.parametrize("df", [pd.DataFrame({"代碼": ["1101"], "股價淨值比": [1.0]}),
                                pd.DataFrame({"代碼": ["2330"], "股價淨值比": [500.0]})], ids=["not_found", "oob"])
def test_deterministic_none_still_cached_control(df):
    seq = _Seq(df, OK_DF)
    with patch(_L1, seq):
        a = SEC._fetch_pbratio_from_twse("2330")
        b = SEC._fetch_pbratio_from_twse("2330")
    assert a == b == 0.0 and seq.n == 1


def test_success_cached_control():
    seq = _Seq(OK_DF, pd.DataFrame())
    with patch(_L1, seq):
        a = SEC._fetch_pbratio_from_twse("2330")
        b = SEC._fetch_pbratio_from_twse("2330")
    assert a == b == pytest.approx(5.5) and seq.n == 1


def test_unexpected_exception_not_cached_value_zero():
    def boom():
        raise RuntimeError("x")
    seq = _Seq(OK_DF)
    with patch(_L1, side_effect=boom):
        assert SEC._fetch_pbratio_from_twse("2330") == 0.0
    with patch(_L1, seq):
        assert SEC._fetch_pbratio_from_twse("2330") == pytest.approx(5.5)   # 例外不快取 → 恢復後取得真值


def test_return_type_float_on_failure():
    with patch(_L1, return_value=pd.DataFrame()):
        r = SEC._fetch_pbratio_from_twse("2330")
    assert isinstance(r, float) and r == 0.0
