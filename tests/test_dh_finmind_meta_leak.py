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


def test_own_meta_written_in_this_call_is_carried(chips_env, monkeypatch):
    """本次呼叫自己寫入的 meta 仍正常帶入 attrs（修法不得把正常值也清掉）。"""
    loader = chips_env(fm='none', twse='none', tpex='none')

    def _inst(stock_id, df, start_str, *, failed=None):
        DL._capture_finmind_meta('inst', {'last_update': '2026-12-01 10:00:00'})
        df = df.copy()
        for c in ('外資', '投信', '自營商', '主力合計'):
            df[c] = 1.0
        return df
    monkeypatch.setattr(DL, '_fetch_finmind_inst_raw', _inst)
    df, err, _ = loader.get_combined_data('2330', 60, True)
    assert err is None and df.attrs['inst_last_update'] == '2026-12-01 10:00:00'
    assert df.attrs['inst_fetched_at'] != ''


def test_cache_hit_path_returns_same_attrs(chips_env, monkeypatch):
    """cache 命中：不重跑 body、attrs 與首次相同（不因全域清除而變）。"""
    loader = chips_env(fm='none', twse='none', tpex='none')
    df1, _, _ = loader.get_combined_data('2330', 60, True)
    DL._FINMIND_META.clear()
    df2, _, _ = loader.get_combined_data('2330', 60, True)
    assert df1.attrs == df2.attrs


def test_concurrent_worker_meta_not_leaked(chips_env, monkeypatch):
    """多緒（INFERENCE 以 threading 實測）：他緒寫入的 meta 不得出現在本緒的結果。"""
    import threading
    loader = chips_env(fm='none', twse='none', tpex='none')
    seeded, go = threading.Event(), threading.Event()

    def _other():
        DL._capture_finmind_meta('price', {'last_update': 'OTHER-THREAD'})
        seeded.set()
        go.wait(5)
    t = threading.Thread(target=_other)
    t.start()
    assert seeded.wait(5)
    box = {}
    w = threading.Thread(target=lambda: box.update(r=loader.get_combined_data('2330', 60, True)))
    w.start(); w.join(30)
    go.set(); t.join(5)
    df, err, _ = box['r']
    assert err is None and df.attrs.get('price_last_update') != 'OTHER-THREAD'


def test_thread_local_dict_facade():
    m = DL._ThreadLocalMeta()
    m['price'] = {'x': 1}
    assert m.get('price') == {'x': 1} and m.get('inst') is None and m.get('inst', {}) == {}
    m.clear()
    assert m.get('price') is None
