"""DH-INST-FILL0（DEC-026 is_imputed）：`data_loader` 補 0 前記錄「哪些列、哪些欄原本是缺值」。

只記錄、不改數值：`df.attrs['imputed_cells'] = {欄: [日期 YYYY-MM-DD]}`（不新增欄位 ⇒ columns 枚舉／iterrows／
pickle schema／astype／concat 對既有 consumer 零變化；attrs 已是本檔既有慣例，如 price_src／inst_src）。
無缺值 ⇒ `{}`。本檔皆實跑行為斷言；負向對照＝拿掉 attrs 賦值 ⇒ 測試必紅。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

import src.data.core.data_loader as DL
from tests.test_v2_silent_fail_b13_q5r2 import chips_env  # noqa: F401  (fixture)

_COLS = ['外資', '投信', '自營商', '主力合計']


def _fake_inst(nan_rows: dict[int, list[str]] | None = None):
    """回傳替身：把法人欄併進 df；nan_rows＝{列位置: [欄…]} 這些格子為 NaN（其餘為非零確定值）。"""
    nan_rows = nan_rows or {}

    def _f(stock_id, df, start_str, *, failed=None):
        df = df.copy()
        for k, c in enumerate(_COLS):
            df[c] = [float((i % 5) + 1 + k) for i in range(len(df))]
        for i, cs in nan_rows.items():
            for c in cs:
                df.loc[df.index[i], c] = np.nan
        return df
    return _f


def _load(chips_env, monkeypatch, nan_rows=None):
    loader = chips_env(fm='none', twse='none', tpex='none')
    monkeypatch.setattr(DL, '_fetch_finmind_inst_raw', _fake_inst(nan_rows))
    df, err, _ = loader.get_combined_data('2330', 60, True)
    assert err is None
    return df


def _dates(df, idx_list):
    return sorted(pd.to_datetime(df['date'].iloc[i]).strftime('%Y-%m-%d') for i in idx_list)


class TestImputedCells:
    def test_no_missing_flags_empty_and_values_unchanged(self, chips_env, monkeypatch):
        df = _load(chips_env, monkeypatch)
        assert df.attrs['imputed_cells'] == {}
        for k, c in enumerate(_COLS):
            assert df[c].notna().all()

    def test_missing_cells_flagged_values_zero_filled_bit_identical(self, chips_env, monkeypatch):
        clean = _load(chips_env, monkeypatch)
        miss = {-1: ['外資'], -3: ['投信', '主力合計']}   # 負位置＝最終輸出（tail）內的列
        df = _load(chips_env, monkeypatch, miss)
        # 旗標：該列該欄為缺值日
        assert df.attrs['imputed_cells'] == {
            '外資': _dates(df, [-1]),
            '投信': _dates(df, [-3]),
            '主力合計': _dates(df, [-3]),
        }
        # 數值：缺值格＝0（修前行為），其餘格與無缺值版逐位相同
        for i, cs in miss.items():
            for c in cs:
                assert df[c].iloc[i] == 0
        for c in _COLS:
            keep = np.ones(len(df), dtype=bool)
            for i, cs in miss.items():
                if c in cs:
                    keep[i] = False
            assert (df[c].to_numpy()[keep] == clean[c].to_numpy()[keep]).all()   # 非缺值格逐位相同
        assert df.drop(columns=_COLS).equals(clean.drop(columns=_COLS))        # 主欄位與無缺值版 equals
        assert list(df.columns) == list(clean.columns)                          # 不新增欄位

    def test_true_zero_is_not_flagged(self, chips_env, monkeypatch):
        loader = chips_env(fm='none', twse='none', tpex='none')

        def _inst_zero(stock_id, df, start_str, *, failed=None):
            df = df.copy()
            for c in _COLS:
                df[c] = 0.0                      # 真 0，不是缺值
            return df
        monkeypatch.setattr(DL, '_fetch_finmind_inst_raw', _inst_zero)
        df, err, _ = loader.get_combined_data('2330', 60, True)
        assert err is None and df.attrs['imputed_cells'] == {}

    def test_attrs_survive_pickle_roundtrip(self, chips_env, monkeypatch):
        import pickle
        df = _load(chips_env, monkeypatch, {-1: ['外資']})
        back = pickle.loads(pickle.dumps(df))
        assert back.attrs['imputed_cells'] == df.attrs['imputed_cells'] and back.equals(df)


class TestRecordFailureDistinguishable:
    def test_record_failure_is_none_not_empty_and_values_unchanged(self, chips_env, monkeypatch):
        miss = {-1: ['外資']}
        ok = _load(chips_env, monkeypatch, miss)
        from pandas.core.indexes.accessors import DatetimeProperties

        def _boom(self, *a, **k):
            raise RuntimeError('injected strftime failure')
        monkeypatch.setattr(DatetimeProperties, 'strftime', _boom)
        bad = _load(chips_env, monkeypatch, miss)
        assert bad.attrs['imputed_cells'] is None          # 記錄失敗 ≠ {}（確認無缺值）
        assert ok.attrs['imputed_cells'] != {} and ok.attrs['imputed_cells'] is not None
        assert bad.equals(ok)                              # 數值逐位不變

class TestNegativeControl:
    def test_removing_attrs_assignment_turns_tests_red(self, chips_env, monkeypatch):
        """突變：拿掉 `df.attrs['imputed_cells'] = ...` ⇒ 旗標不存在 ⇒ 上面的斷言必紅。"""
        path = pathlib.Path(DL.__file__)
        src = path.read_text(encoding='utf-8')
        old = "df.attrs['imputed_cells'] = _imputed_cells"
        assert src.count(old) == 1
        spec = importlib.util.spec_from_loader('_mutant_dl_imp', loader=None)
        m = importlib.util.module_from_spec(spec)
        m.__file__ = str(path)
        sys.modules['_mutant_dl_imp'] = m
        try:
            exec(compile(src.replace(old, 'pass'), str(path), 'exec'), m.__dict__)
        finally:
            sys.modules.pop('_mutant_dl_imp', None)
        loader = chips_env(fm='none', twse='none', tpex='none')
        monkeypatch.setattr(m, '_yf_dl', DL._yf_dl)
        monkeypatch.setattr(m, '_fetch_finmind_inst_raw', _fake_inst({0: ['外資']}))
        monkeypatch.setattr(m, 'get_stock_name', lambda s: '測試股')
        monkeypatch.setattr(m, '_fetch_finmind_margin_raw', lambda sid, df, s: (df, 'missing'))
        monkeypatch.setattr(m, '_bps_dl', DL._bps_dl)
        ldr = m.StockDataLoader.__new__(m.StockDataLoader)
        ldr.dl = None
        df, err, _ = m.StockDataLoader._get_combined_data_body.__wrapped__(ldr, '2330', 60, True) \
            if hasattr(m.StockDataLoader._get_combined_data_body, '__wrapped__') \
            else m.StockDataLoader._get_combined_data_body(ldr, '2330', 60, True)
        assert 'imputed_cells' not in df.attrs
