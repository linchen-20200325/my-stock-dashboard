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


def test_cache_hit_path_keeps_own_meta(chips_env, monkeypatch):
    """cache 命中（走 FinMind 有 meta 的路徑）：第二次不重抓，meta 仍是首次自寫的值。"""
    loader = chips_env(fm='none', twse='none', tpex='none')
    calls = {'n': 0}

    def _inst(stock_id, df, start_str, *, failed=None):
        calls['n'] += 1
        DL._capture_finmind_meta('inst', {'last_update': 'OWN-1'})
        df = df.copy()
        for c in ('外資', '投信', '自營商', '主力合計'):
            df[c] = 1.0
        return df
    monkeypatch.setattr(DL, '_fetch_finmind_inst_raw', _inst)
    df1, _, _ = loader.get_combined_data('2330', 60, True)
    DL._FINMIND_META.clear()                       # 模擬他次呼叫已清掉全域狀態
    df2, _, _ = loader.get_combined_data('2330', 60, True)
    assert calls['n'] == 1                         # 真命中（未重抓）
    assert df1.attrs['inst_last_update'] == df2.attrs['inst_last_update'] == 'OWN-1'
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


def _inflight_meta_observed(chips_env, monkeypatch):
    """A 緒在 `_fetch_finmind_inst_raw` 寫入自己的 meta 後等待；B 緒完整跑一次 get_combined_data；回 A 結果的 inst_last_update。"""
    import threading
    loader = chips_env(fm='none', twse='none', tpex='none')
    a_in, b_done = threading.Event(), threading.Event()

    def _inst(stock_id, df, start_str, *, failed=None):
        if stock_id == '2330':
            DL._capture_finmind_meta('inst', {'last_update': 'A-OWN'})
            a_in.set()
            assert b_done.wait(10)
        df = df.copy()
        for c in ('外資', '投信', '自營商', '主力合計'):
            df[c] = 1.0
        return df
    monkeypatch.setattr(DL, '_fetch_finmind_inst_raw', _inst)
    box = {}
    ta = threading.Thread(target=lambda: box.update(a=loader.get_combined_data('2330', 60, True)))
    ta.start()
    assert a_in.wait(10)
    loader.get_combined_data('2317', 60, True)     # B：其 body 起點的 clear() 不得清掉 A 進行中的 meta
    b_done.set()
    ta.join(30)
    df, err, _ = box['a']
    assert err is None
    return df.attrs['inst_last_update']


def test_inflight_meta_not_wiped_by_other_thread(chips_env, monkeypatch):
    assert _inflight_meta_observed(chips_env, monkeypatch) == 'A-OWN'


def test_mutation_global_meta_wipes_inflight_meta(chips_env, monkeypatch):
    """突變：把 thread-local 換成「全域 dict＋body 起點 clear」⇒ 他緒的 clear 會清掉本緒進行中的 meta ⇒ 上一條必紅。"""
    class _GlobalMeta:
        def __init__(self):
            self._d = {}

        def get(self, k, default=None):
            return self._d.get(k, default)

        def __setitem__(self, k, v):
            self._d[k] = v

        def __getitem__(self, k):
            return self._d[k]

        def clear(self):
            self._d.clear()
    monkeypatch.setattr(DL, '_FINMIND_META', _GlobalMeta())
    assert _inflight_meta_observed(chips_env, monkeypatch) != 'A-OWN'
