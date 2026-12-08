"""DH-FINMIND-META-LEAK：`_FINMIND_META`（模組全域）跨檔殘留。

A 檔經 FinMind 取得 meta（`_capture_finmind_meta`）；B 檔 price 走 Yahoo（不呼叫 `_capture_finmind_meta('price')`），
修前 B 的 `price_last_update`／`price_fetched_at` 讀到 A 的值（別檔時間戳看起來正常）。
"""
from __future__ import annotations

import pandas as pd

import src.data.core.data_loader as DL
from tests.test_v2_silent_fail_b13_q5r2 import chips_env  # noqa: F401  (fixture)

_A_LU = '2000-01-01 00:00:00'


def test_price_meta_not_inherited_from_previous_stock(chips_env, monkeypatch):
    loader = chips_env(fm='none', twse='none', tpex='none')          # B：price 走 Yahoo（chips_env 的 _yf_dl 替身）
    DL._FINMIND_META.clear()
    DL._capture_finmind_meta('price', {'last_update': _A_LU})          # A 檔（FinMind 路徑）留下的 meta
    a_fetched = DL._FINMIND_META['price']['fetched_at']
    df, err, _ = loader.get_combined_data('2330', 60, True)
    assert err is None and df.attrs['price_src'] == 'yahoo_adj'
    assert df.attrs.get('price_last_update') != _A_LU, "B 檔 price_last_update 不得是 A 檔的值"
    assert df.attrs.get('price_fetched_at') != a_fetched or a_fetched == ''
