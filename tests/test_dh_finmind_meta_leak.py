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


# ───────────────────────── 交互負控（#1543 XV-M3 × #1544 META-LEAK，合併後碼） ─────────────────────────
# GPT c7535183915 義務：兩支各自綠不代表合併後驗。以下在「兩邊都在」的碼上跑。
# 單邊碼重現（各自會紅的那一條）：見各測試 docstring。
import tests.test_v2_silent_fail_b13_q5r2 as _Q  # noqa: E402

_NO_DATA = (None, "❌ 查無資料", None)


def _yf_empty(*_a, **_k):
    return pd.DataFrame()


def _arm_fail(chips_env, monkeypatch, fm):
    loader = chips_env(fm=fm, twse='none', tpex='none')
    monkeypatch.setattr(DL, '_yf_dl', _yf_empty)
    DL._combined_inst_fail_cooldown.clear()
    DL._FINMIND_META.clear()
    return loader


def _calls_counter(monkeypatch):
    calls = {'n': 0}
    real = DL._bps_dl

    def _wrapped():
        sess = real()
        orig = sess.get

        def _get(*a, **k):
            calls['n'] += 1
            return orig(*a, **k)
        sess.get = _get
        return sess
    monkeypatch.setattr(DL, '_bps_dl', _wrapped)
    return calls


def test_x1_failure_not_cached_with_meta_fix_present(chips_env, monkeypatch):
    """(1a) META-LEAK 的 thread-local／clear 存在下，FinMind 失敗＋Yahoo 空仍「不入快取」：恢復後拿得到資料。
    單邊重現：在 c31efd69（無 #1543）上本條紅（失敗被 st.cache_data 快取 1h，恢復後仍回查無資料）：
      git worktree add /tmp/wt_a c31efd69 && cp tests/test_dh_finmind_meta_leak.py /tmp/wt_a/tests/ &&
      (cd /tmp/wt_a && python -m pytest tests/test_dh_finmind_meta_leak.py -q -p no:cacheprovider -k test_x1_failure)"""
    loader = _arm_fail(chips_env, monkeypatch, 'quota')
    assert tuple(loader.get_combined_data('2330', 180, True)) == _NO_DATA
    monkeypatch.setattr(DL, '_yf_dl', _Q._yf_price_frame)
    monkeypatch.setattr(DL._combined_inst_fail_cooldown, 'seconds', 0)
    df, err, _ = loader.get_combined_data('2330', 180, True)
    assert err is None and df is not None and len(df) > 0


def test_x1b_genuine_empty_200_still_cached_with_meta_fix_present(chips_env, monkeypatch):
    """(1b) 真空 200（非失敗）在 META-LEAK 修正存在下仍入快取：第二次不再打上游。"""
    loader = _arm_fail(chips_env, monkeypatch, 'none')
    calls = _calls_counter(monkeypatch)
    assert tuple(loader.get_combined_data('2330', 180, True)) == _NO_DATA
    n1 = calls['n']
    monkeypatch.setattr(DL._combined_inst_fail_cooldown, 'seconds', 0)
    assert tuple(loader.get_combined_data('2330', 180, True)) == _NO_DATA
    assert n1 >= 1 and calls['n'] == n1


def test_x2_meta_not_inherited_after_xvm3_failure_path(chips_env, monkeypatch):
    """(2a) #1543 失敗路徑（_CachedFailure／冷卻）觸發後，下一檔（Yahoo 價）的時間戳不得殘留前檔 meta。
    單邊重現：在 156420fc（無 #1544）上本條紅（失敗那檔的 body 不清 meta，前檔 A-LU 漏進下一檔）：
      git worktree add /tmp/wt_b 156420fc && cp tests/test_dh_finmind_meta_leak.py /tmp/wt_b/tests/ &&
      (cd /tmp/wt_b && python -m pytest tests/test_dh_finmind_meta_leak.py -q -p no:cacheprovider -k test_x2_meta)"""
    loader = _arm_fail(chips_env, monkeypatch, 'down')                   # 'down'：網路例外，失敗檔自己不寫 price meta
    DL._capture_finmind_meta('price', {'last_update': 'A-LU'})          # 前一檔（FinMind 路徑）遺留
    assert tuple(loader.get_combined_data('9999', 180, True)) == _NO_DATA   # 失敗路徑（_CachedFailure）
    loader = chips_env(fm='none', twse='none', tpex='none')              # 下一檔：FinMind 200＋空（不寫 price meta）→ price 走 Yahoo
    monkeypatch.setattr(DL, '_yf_dl', _Q._yf_price_frame)
    df, err, _ = loader.get_combined_data('2330', 180, True)
    assert err is None and df.attrs['price_src'].startswith('yahoo')
    assert df.attrs.get('price_last_update') != 'A-LU', "失敗路徑後下一檔不得讀到前檔 price_last_update"


def test_x2b_cache_hit_attrs_unchanged_after_failure_path(chips_env, monkeypatch):
    """(2b) 失敗路徑觸發後，成功檔 cache 命中時 attrs 與首次相同（命中不重跑 body，不被後來的 meta 改寫）。
    單邊：兩側碼皆不改命中路徑；本條為合併後回歸鎖（單邊碼預期綠）。"""
    loader = _arm_fail(chips_env, monkeypatch, 'quota')
    assert tuple(loader.get_combined_data('9999', 180, True)) == _NO_DATA
    monkeypatch.setattr(DL, '_yf_dl', _Q._yf_price_frame)
    df1, err1, _ = loader.get_combined_data('2330', 180, True)
    assert err1 is None
    snap = {k: df1.attrs.get(k) for k in ('price_last_update', 'price_fetched_at', 'inst_last_update', 'margin_last_update')}
    DL._capture_finmind_meta('price', {'last_update': 'LATER'})          # 命中前他次呼叫弄髒本緒 meta
    df2, err2, _ = loader.get_combined_data('2330', 180, True)
    assert err2 is None
    assert {k: df2.attrs.get(k) for k in snap} == snap
