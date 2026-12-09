"""DH-LI-OI-COERCE（DEC-038 L2087 第 2、3 類）：`leading_indicators` 未平倉欄 NaN／缺欄不補 0。

修前 `int(row.get(col, 0) or 0)`：NaN 為 truthy ⇒ `int(NaN)` 拋 ValueError；缺欄／None 被補 0。
修後：NaN／None／缺欄／非有限 ⇒ 該日該指標 None（沿用既有 None 規則），真 0 仍為 0，有效值逐位不變。
本檔皆實跑行為斷言；負向對照＝把 `_oi_int` 換回修前寫法 ⇒ NaN 測試必紅。
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

import shared.cache_layer as CL
import src.data.macro.leading_indicators as LI
from tests.test_batch_z25 import _DK, _D, _GOLDEN_FAST, _GOLDEN_OI, _MTX, _TX, _frame, _oi, _patch

NAN = float('nan')


def _with(frame: pd.DataFrame, i: int, col: str, val, inst='外資') -> pd.DataFrame:
    """把第 i 天（外資列）的 col 改成 val（None 時刪欄）。"""
    f = frame.copy()
    m = (f['date'] == _D[i].isoformat()) & (f['institutional_investors'] == inst)
    if val == 'DROP':
        return f.drop(columns=[col])
    f[col] = f[col].astype(float)
    f.loc[m, col] = val
    return f


_LO, _SH = 'long_open_interest_balance_volume', 'short_open_interest_balance_volume'


class TestHelper:
    @pytest.mark.parametrize('v', [None, NAN, float('inf'), -float('inf'), np.nan, 'abc', pd.NA, pd.NaT])
    def test_non_finite_or_bad_is_none(self, v):
        assert LI._oi_num(v) is None and LI._oi_int(v) is None

    def test_true_zero_and_valid_values_unchanged(self):
        assert LI._oi_int(0) == 0 and type(LI._oi_int(0)) is int
        assert LI._oi_int(1234) == 1234 and LI._oi_int('56') == 56 and LI._oi_int(7.0) == 7
        assert LI._oi_num(0.0) == 0.0 and LI._oi_num(1.5) == 1.5


class TestFinmindFutOi:
    def test_valid_golden_unchanged(self, monkeypatch):
        first, *_ = _oi(monkeypatch, _frame(_TX), _frame(_MTX))
        assert first == _GOLDEN_OI

    @pytest.mark.parametrize('col', [_LO, _SH])
    def test_nan_row_whole_window_falls_back_to_taifex_no_exception(self, monkeypatch, col):
        # AI2 裁定 B：含 NaN ⇒ 比照修前整窗走 TAIFEX 備援（本測離線 ⇒ {}），不補 0、不拋例外
        seen = []
        _orig = LI.ymd_to_slash   # 只有 TAIFEX 備援會呼叫 ⇒ 以此偵測「備援確實被觸發」
        monkeypatch.setattr(LI, 'ymd_to_slash', lambda x: seen.append(x) or _orig(x))
        first, *_ = _oi(monkeypatch, _with(_frame(_TX), 1, col, NAN), _frame(_MTX))
        assert first == {} and seen

    def test_mtx_nan_whole_window_falls_back(self, monkeypatch):
        first, *_ = _oi(monkeypatch, _frame(_TX), _with(_frame(_MTX), 2, _LO, NAN))
        assert first == {}

    def test_missing_column_never_zero_filled(self, monkeypatch):
        first, *_ = _oi(monkeypatch, _with(_frame(_TX), 0, _LO, 'DROP'), _frame(_MTX))
        assert 0 not in [v for k, v in first.items() if k in _DK[:1]] or first.get(_DK[0]) is None
        assert first.get(_DK[0]) is None

    def test_true_zero_stays_zero(self, monkeypatch):
        # _TX 第 4 天 (0, 0) 與 _MTX 第 4 天皆非 0；以兩支皆 0 的日子驗證真 0 ⇒ 0（非 None）。
        tx = _with(_with(_frame(_TX), 3, _LO, 0), 3, _SH, 0)
        mtx = _with(_with(_frame(_MTX), 3, _LO, 0), 3, _SH, 0)
        first, *_ = _oi(monkeypatch, tx, mtx)
        assert first[_DK[3]] == 0 and type(first[_DK[3]]) is int


def _fast(mp, tmp_path, tx, mtx, txo=None):
    import itertools
    _patch(mp, tx, mtx)
    base = LI.finmind_get

    def _fake(ds, did, s, e, tok=''):
        if ds == 'TaiwanOptionInstitutionalInvestors' and txo is not None:
            return txo.copy()
        return base(ds, did, s, e, tok)

    mp.setattr(LI, 'finmind_get', _fake)
    mp.setattr(CL, '_PKL_DIR', str(tmp_path))
    df = LI.build_leading_fast(days=7, token=f'oic-{id(tx)}-{id(txo)}')
    return df.set_index('_date')


def _txo(vals_nan_day=None, nan_col=None, amt_nan=None):
    rows = []
    for i, d in enumerate(_D):
        for cp, v in (('買權', (100, 50)), ('賣權', (80, 70))):
            r = dict(date=d.isoformat(), call_put=cp, institutional_investors='外資',
                     long_open_interest_balance_volume=v[0], short_open_interest_balance_volume=v[1],
                     long_open_interest_balance_amount=1000.0 * (i + 1), short_open_interest_balance_amount=500.0)
            if vals_nan_day == i and cp == '買權' and nan_col:
                r[nan_col] = NAN
            if amt_nan == i and cp == '賣權':
                r['long_open_interest_balance_amount'] = NAN
            rows.append(r)
    return pd.DataFrame(rows)


class TestBuildLeadingFast:
    def test_valid_golden_unchanged(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX))
        assert [df['外資大小'].get(k) for k in _DK] == _GOLDEN_FAST

    def test_nan_fut_row_day_none_others_unchanged(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _with(_frame(_TX), 1, _SH, NAN), _frame(_MTX))
        got = [df['外資大小'].get(k) for k in _DK]
        assert pd.isna(got[1])
        assert [got[i] for i in (0, 2, 3, 4)] == [_GOLDEN_FAST[i] for i in (0, 2, 3, 4)]

    def test_missing_fut_column_none_not_zero(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _with(_frame(_TX), 0, _SH, 'DROP'), _frame(_MTX))
        assert all(pd.isna(df['外資大小'].get(k)) or df['外資大小'].get(k) != 0 for k in _DK)
        assert pd.isna(df['外資大小'].get(_DK[0]))

    def test_txo_valid_pcr_and_opt(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo())
        assert df['選PCR'].get(_DK[0]) == round(150 / 150 * 100, 1)
        assert df['外(選)'].get(_DK[0]) == round((1000 - 500 - 1000 + 500) / 10)

    def test_txo_nan_volume_pcr_none_opt_kept(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo(2, _LO))
        assert pd.isna(df['選PCR'].get(_DK[2]))
        assert df['選PCR'].get(_DK[1]) == 100.0
        assert not pd.isna(df['外(選)'].get(_DK[1]))

    def test_txo_nan_amount_opt_none(self, monkeypatch, tmp_path):
        df = _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX), _txo(amt_nan=3))
        assert pd.isna(df['外(選)'].get(_DK[3]))
        assert df['選PCR'].get(_DK[3]) == 100.0
        assert not pd.isna(df['外(選)'].get(_DK[2]))


class TestNegativeControl:
    def test_old_coercion_makes_nan_test_red(self, monkeypatch):
        """還原修前寫法 ⇒ NaN 列不再得 None（拋例外或被補值）＝守衛有咬合力。"""
        def _old(v):
            return int(v or 0)
        monkeypatch.setattr(LI, '_oi_int', _old)
        with pytest.raises((ValueError, AssertionError)):
            first, *_ = _oi(monkeypatch, _with(_frame(_TX), 1, _SH, NAN), _frame(_MTX))
            exp = dict(_GOLDEN_OI)
            exp[_DK[1]] = None
            assert first == exp


class TestTaifexLeekFallback:
    """TAIFEX 韭菜備援（`taifex_mtx_data`）：法人列多／空口數缺值 ⇒ 該日 None，不補 0。"""

    @staticmethod
    def _run(monkeypatch, rows, oi='100'):
        calls = iter([rows, [['MTX'] + [''] * 11 + [oi]]])
        monkeypatch.setattr(LI, 'taifex_post', lambda *a, **k: '<html/>')
        monkeypatch.setattr(LI, 'find_data_table', lambda *a, **k: None)
        monkeypatch.setattr(LI, 'expand_table_elem', lambda t: next(calls))
        return LI.taifex_mtx_data('20261201')   # 包裝層：壞日的 _CachedFailure 取回 payload(None)

    @staticmethod
    def _row(ident, lo, so):
        r = [''] * 13
        r[0], r[7], r[9] = ident, lo, so
        return r

    def _rows(self, lo='10', so='30'):
        head = ['0', '小型臺指期貨'] + [''] * 13
        return [head, self._row('外資', lo, so), self._row('投信', '5', '5')]

    def test_valid_unchanged(self, monkeypatch):
        r = self._run(monkeypatch, self._rows())
        assert r == (round((35 - 15) / 100 * 1000) / 10, 100)

    @pytest.mark.parametrize('bad', ['', '-', 'nan', 'NaN', '--'])
    def test_missing_cell_is_none_not_zero(self, monkeypatch, bad):
        assert self._run(monkeypatch, self._rows(lo=bad)) is None
        assert self._run(monkeypatch, self._rows(so=bad)) is None

    def test_true_zero_stays_zero(self, monkeypatch):
        r = self._run(monkeypatch, self._rows(lo='0', so='0'))
        assert r is not None

    def test_bad_day_marked_and_raises_cached_failure_internally(self, monkeypatch):
        from shared.fail_cooldown import CachedFailure
        self._run(monkeypatch, self._rows(lo='-'))
        assert getattr(LI._TAIFEX_OI_TL, 'bad_day', None) == '20261201'
        raw = LI.taifex_mtx_data.__wrapped__          # 未包裝函式：壞日 ⇒ 拋 CachedFailure（不入 st.cache）
        calls = iter([self._rows(lo='-'), [['MTX'] + [''] * 11 + ['100']]])
        monkeypatch.setattr(LI, 'expand_table_elem', lambda t: next(calls))
        with pytest.raises(CachedFailure):
            raw('20261201')
        self._run(monkeypatch, self._rows())           # 乾淨結果 ⇒ 解除標記
        assert LI._TAIFEX_OI_TL.bad_day is None

    def test_bad_flag_is_thread_local_no_cross_thread_clear(self, monkeypatch):
        import threading
        self._run(monkeypatch, self._rows(lo='-'))           # 本緒標壞日
        seen = {}

        def other():                                        # 另一緒的乾淨呼叫不得解除本緒標記
            LI._TAIFEX_OI_TL.bad_day = None
            seen['other'] = getattr(LI._TAIFEX_OI_TL, 'bad_day', None)
        th = threading.Thread(target=other)
        th.start(); th.join()
        assert seen['other'] is None
        assert LI._TAIFEX_OI_TL.bad_day == '20261201'


class TestBadDaysNotCached:
    def test_finmind_fut_oi_bad_day_not_cached(self, monkeypatch):
        first, second, n1, n2 = _oi(monkeypatch, _with(_frame(_TX), 1, _SH, NAN), _frame(_MTX), ctx=True)
        assert first == second == {}
        assert n1 == 2 and n2 == 2          # 第二次照樣重抓（含壞日 ⇒ 備援且不入快取）

    def test_finmind_fut_oi_clean_still_cached(self, monkeypatch):
        _f, _s, n1, n2 = _oi(monkeypatch, _frame(_TX), _frame(_MTX), ctx=True)
        assert n1 == 2 and n2 == 0

    @pytest.mark.parametrize('kind', ['fut', 'txo'])
    def test_build_leading_fast_bad_day_no_pkl(self, monkeypatch, tmp_path, kind):
        import os
        tx = _with(_frame(_TX), 1, _SH, NAN) if kind == 'fut' else _frame(_TX)
        txo = _txo(2, _LO) if kind == 'txo' else None
        _fast(monkeypatch, tmp_path, tx, _frame(_MTX), txo)
        assert not any(f.endswith('.pkl') for f in os.listdir(tmp_path))

    def test_build_leading_fast_taifex_leek_bad_day_no_pkl(self, monkeypatch, tmp_path):
        import os
        import types
        _patch(monkeypatch, _frame(_TX), _frame(_MTX))
        monkeypatch.setattr(LI, '_bps', lambda: types.SimpleNamespace(get=lambda *a, **k: types.SimpleNamespace(status_code=200)))
        monkeypatch.setattr(LI, 'taifex_pcr', lambda *a, **k: {})
        monkeypatch.setattr(LI, 'taifex_large_trader', lambda d: None)
        def _bad(d):
            LI._TAIFEX_OI_TL.bad_day = d
            return None
        monkeypatch.setattr(LI, 'taifex_mtx_data', _bad)
        monkeypatch.setattr(CL, '_PKL_DIR', str(tmp_path))
        LI.build_leading_fast(days=7, token='oic-leek-bad')
        assert not any(f.endswith('.pkl') for f in os.listdir(tmp_path))
        LI._TAIFEX_OI_TL.bad_day = None

    def test_build_leading_fast_clean_writes_pkl(self, monkeypatch, tmp_path):
        import os
        _fast(monkeypatch, tmp_path, _frame(_TX), _frame(_MTX))
        assert any(f.endswith('.pkl') for f in os.listdir(tmp_path))



# ══════════════════════════════════════════════════════════════════════════
# 還原鏈（本 repo 慣例；寫法照 `tests/test_c1_observability.py::c1_revert_for`）
# `OI_COERCE_REVERT_PAIRS`：「修後逐字 → 修前逐字」；`oi_coerce_revert_for` 換回修前（無 pair／已換回則原樣，只套一次）。
# ══════════════════════════════════════════════════════════════════════════
_LI_REL = 'src/data/macro/leading_indicators.py'
OI_COERCE_BASE_SHA = '42519d4f79b40c6179603172c99511b0a008e40e8d879195a7d58eddd0d86739'   # origin/main 9e45783b 該檔 sha256

OI_COERCE_REVERT_PAIRS = (('\n'
  '\n'
  'def _oi_num(v):\n'
  '    """未平倉欄位的數值化：NaN／None／缺欄／非有限值／不可轉 ⇒ None（缺值），真 0 ⇒ 0.0，有效值 ⇒ float。\n'
  '\n'
  '    DH-LI-OI-COERCE（DEC-038 類2「缺值不填 0」＋類3「擋非有限值」；DEC-026）：\n'
  '    舊寫法 `int(x or 0)`／`float(x or 0)` 的 `or 0` 擋不住 NaN（NaN 為 truthy）⇒ `int(NaN)` 拋 ValueError、\n'
  '    `float(NaN)` 把 NaN 傳下去；`row.get(欄, 0)` 與 `None or 0` 又把缺欄／None 默默補成 0。\n'
  '    呼叫端遇 None 須把「該日」記缺值（沿用既有 None 規則），不得補 0 或其他中性值。\n'
  '    """\n'
  '    if v is None:\n'
  '        return None\n'
  '    try:\n'
  '        x = float(pd.to_numeric(v, errors="coerce"))\n'
  '    except (TypeError, ValueError):\n'
  '        return None\n'
  '    return x if math.isfinite(x) else None\n'
  '\n'
  '\n'
  'def _oi_int(v):\n'
  '    """同 `_oi_num`，但有效值依舊式 `int()` 截斷（與修前逐位相同）；缺值回 None。"""\n'
  '    x = _oi_num(v)\n'
  '    return None if x is None else int(x)\n'
  '\n'
  '# ════════════════════════════════════════════════════════\n',
  '\n# ════════════════════════════════════════════════════════\n'),
 ('            _fut_parts = {"TX": {}, "MTX": {}}\n'
  '            _fut_bad = set()   # DH-LI-OI-COERCE：任一支該日有 NaN／缺欄 ⇒ 該日整日缺值\n'
  '            for df, factor, _cid in [(df_tx, 1.0, "TX"),\n',
  '            _fut_parts = {"TX": {}, "MTX": {}}\n'
  '            for df, factor, _cid in [(df_tx, 1.0, "TX"),\n'),
 ('                    dk = str(row["date"]).replace("-","")\n'
  '                    long_  = _oi_int(row.get("long_open_interest_balance_volume"))\n'
  '                    short_ = _oi_int(row.get("short_open_interest_balance_volume"))\n'
  '                    if long_ is None or short_ is None:        # DH-LI-OI-COERCE：NaN／缺欄 ⇒ 該日缺值，不補 0\n'
  '                        _fut_bad.add(dk)\n'
  '                        continue\n'
  '                    _part[dk] = _part.get(dk, 0) + (long_ - short_) * factor\n',
  '                    dk = str(row["date"]).replace("-","")\n'
  '                    long_  = int(row.get("long_open_interest_balance_volume",  0) or 0)\n'
  '                    short_ = int(row.get("short_open_interest_balance_volume", 0) or 0)\n'
  '                    _part[dk] = _part.get(dk, 0) + (long_ - short_) * factor\n'),
 ('            _tx_p, _mtx_p = _fut_parts["TX"], _fut_parts["MTX"]\n'
  '            if _fut_bad:\n'
  '                # DH-LI-OI-COERCE（AI2 裁定 B）：窗口內含壞值 ⇒ 視同「主源失敗」整窗走 TAIFEX 備援、本次不快取。\n'
  '                #   與修前逐值對照：NaN／inf／pd.NA／不可解析字串＝修前拋例外→備援，修後同（等價）；\n'
  '                #   None／空字串／缺欄＝修前靜默補 0（不備援），修後視為缺值並觸發備援（DEC-038 類2，多觸發，屬修錯）；\n'
  '                #   "12.5" 字串小數＝修前拋例外→備援，修後取 12 不觸發（少觸發；FinMind 實為數值型，影響可忽略）。\n'
  '                print(f"[fut_oi] ⚠️ FinMind 外資 OI 含 NaN／非有限／缺值(None／空／缺欄) {len(_fut_bad)} '
  '天{sorted(_fut_bad)[:5]} → "\n'
  '                      f"視同主源失敗，整窗走 TAIFEX 備援、本次不快取(不補 0)")\n'
  '                result = {}\n'
  '                _cacheable = False\n'
  '            elif set(_tx_p) & set(_mtx_p):\n'
  '                result = {dk: (_tx_p[dk] + _mtx_p[dk] if (dk in _tx_p and dk in _mtx_p) else None)\n',
  '            _tx_p, _mtx_p = _fut_parts["TX"], _fut_parts["MTX"]\n'
  '            if set(_tx_p) & set(_mtx_p):\n'
  '                result = {dk: (_tx_p[dk] + _mtx_p[dk] if (dk in _tx_p and dk in _mtx_p) else None)\n'),
 ('\n'
  'import threading as _th_oi\n'
  '# DH-LI-OI-COERCE：本執行緒最近一次 taifex_mtx_data 遇法人列缺值的日期（供 build_leading_fast 判定不寫 pkl）。\n'
  '#   以 thread-local 而非模組全域：Streamlit 多 session／多執行緒下，A 的壞日標記不會被 B 的乾淨結果解除（無跨緒共享可變狀態）；\n'
  '#   壞日不入快取 ⇒ 該次必在呼叫緒內實際執行函式，旗標與呼叫同緒；快取命中者必為乾淨結果（呼叫端先清旗標）。\n'
  '_TAIFEX_OI_TL = _th_oi.local()\n'
  '\n'
  '\n'
  '@_safe_cache(ttl=TTL_30MIN, show_spinner=False)\n',
  '\n@_safe_cache(ttl=TTL_30MIN, show_spinner=False)\n'),
 ('    inst_long = inst_short = total_oi = None\n'
  '    _oi_bad = False   # DH-LI-OI-COERCE：任一法人列多／空口數缺值 ⇒ 整日韭菜缺值（None），不補 0、不快取\n'
  '    try:\n',
  '    inst_long = inst_short = total_oi = None\n    try:\n'),
 ('                    identity = str(row[2]).strip()\n'
  '                    lo = to_num(row[9],  as_int=True)\n'
  '                    so = to_num(row[11], as_int=True)\n'
  '                elif n == 13:\n',
  '                    identity = str(row[2]).strip()\n'
  '                    lo = to_num(row[9],  as_int=True) or 0\n'
  '                    so = to_num(row[11], as_int=True) or 0\n'
  '                elif n == 13:\n'),
 ('                    identity = str(row[0]).strip()\n'
  '                    lo = to_num(row[7],  as_int=True)\n'
  '                    so = to_num(row[9],  as_int=True)\n'
  '                else:\n',
  '                    identity = str(row[0]).strip()\n'
  '                    lo = to_num(row[7],  as_int=True) or 0\n'
  '                    so = to_num(row[9],  as_int=True) or 0\n'
  '                else:\n'),
 ('                if identity in ("自營商","投信","外資","外資及陸資"):\n'
  '                    if lo is None or so is None:\n'
  '                        _oi_bad = True\n'
  '                        continue\n'
  '                    long_sum  += lo\n',
  '                if identity in ("自營商","投信","外資","外資及陸資"):\n                    long_sum  += lo\n'),
 ('                    short_sum += so\n'
  '            if long_sum + short_sum > 0 and not _oi_bad:\n'
  '                inst_long, inst_short = long_sum, short_sum\n',
  '                    short_sum += so\n'
  '            if long_sum + short_sum > 0:\n'
  '                inst_long, inst_short = long_sum, short_sum\n'),
 ('\n'
  '    if _oi_bad:\n'
  '        _TAIFEX_OI_TL.bad_day = date_ymd\n'
  '        raise _CachedFailure(None)   # 壞日 ⇒ 回 None 但不入快取（DEC-038 類1；_safe_cache 取回 payload）\n'
  '    _TAIFEX_OI_TL.bad_day = None\n'
  '    if inst_long is None or inst_short is None or total_oi is None:\n',
  '\n    if inst_long is None or inst_short is None or total_oi is None:\n'),
 ('    _fut_parts = {"TX": {}, "MTX": {}}\n'
  '    _fut_bad2 = set()   # DH-LI-OI-COERCE：任一支該日有 NaN／缺欄 ⇒ 該日整日缺值\n'
  '    _oi_any_bad = False  # DH-LI-OI-COERCE：本次任一路徑有 NaN／缺欄壞日 ⇒ 結果不入 pkl 快取（DEC-038 類1）\n'
  '    for df, factor, _cid in [(df_tx, 1.0, "TX"),\n',
  '    _fut_parts = {"TX": {}, "MTX": {}}\n    for df, factor, _cid in [(df_tx, 1.0, "TX"),\n'),
 ('            dk = str(row["date"]).replace("-", "")\n'
  '            lo = _oi_int(row.get("long_open_interest_balance_volume"))\n'
  '            sh = _oi_int(row.get("short_open_interest_balance_volume"))\n'
  '            if lo is None or sh is None:                   # DH-LI-OI-COERCE：NaN／缺欄 ⇒ 該日缺值，不補 0\n'
  '                _fut_bad2.add(dk)\n'
  '                continue\n'
  '            _part[dk] = _part.get(dk, 0) + round((lo - sh) * factor)\n',
  '            dk = str(row["date"]).replace("-", "")\n'
  '            lo = int(pd.to_numeric(row.get("long_open_interest_balance_volume",  0), errors="coerce") or '
  '0)\n'
  '            sh = int(pd.to_numeric(row.get("short_open_interest_balance_volume", 0), errors="coerce") or '
  '0)\n'
  '            _part[dk] = _part.get(dk, 0) + round((lo - sh) * factor)\n'),
 ('            _part[dk] = _part.get(dk, 0) + round((lo - sh) * factor)\n'
  '    for _dk_bad in _fut_bad2:\n'
  '        for _pp in _fut_parts.values():\n'
  '            _pp.pop(_dk_bad, None)\n'
  '    _tx_net, _mtx_net = _fut_parts["TX"], _fut_parts["MTX"]\n',
  '            _part[dk] = _part.get(dk, 0) + round((lo - sh) * factor)\n'
  '    _tx_net, _mtx_net = _fut_parts["TX"], _fut_parts["MTX"]\n'),
 ('    _tx_net, _mtx_net = _fut_parts["TX"], _fut_parts["MTX"]\n'
  '    fut_net = {dk: (_tx_net[dk] + _mtx_net[dk] if (dk in _tx_net and dk in _mtx_net and dk not in '
  '_fut_bad2) else None)\n'
  '               for dk in dict.fromkeys([*_tx_net, *_mtx_net, *sorted(_fut_bad2)])}   # 鍵序同修前(TX '
  '先)；缺值日附在尾端\n'
  '    if _fut_bad2:\n'
  '        _oi_any_bad = True\n'
  '        print(f"[LI-v8] ⚠️ 外資期貨 OI 含 NaN／缺欄 {len(_fut_bad2)} 天 → 記缺值(不補 0):{sorted(_fut_bad2)[:5]}")\n'
  '    # 任一支整體沒有可用的外資列（空表／缺欄／白名單 0 命中）⇒ 本次結果不寫快取（函式尾）。\n',
  '    _tx_net, _mtx_net = _fut_parts["TX"], _fut_parts["MTX"]\n'
  '    fut_net = {dk: (_tx_net[dk] + _mtx_net[dk] if (dk in _tx_net and dk in _mtx_net) else None)\n'
  '               for dk in dict.fromkeys([*_tx_net, *_mtx_net])}   # 鍵序同修前(TX 先)\n'
  '    # 任一支整體沒有可用的外資列（空表／缺欄／白名單 0 命中）⇒ 本次結果不寫快取（函式尾）。\n'),
 ('    # 任一支整體沒有可用的外資列（空表／缺欄／白名單 0 命中）⇒ 本次結果不寫快取（函式尾）。\n'
  '    _fut_complete = bool(_tx_net) and bool(_mtx_net) and not _fut_bad2\n'
  '    _fut_half = sorted(dk for dk, v in fut_net.items() if v is None)\n',
  '    # 任一支整體沒有可用的外資列（空表／缺欄／白名單 0 命中）⇒ 本次結果不寫快取（函式尾）。\n'
  '    _fut_complete = bool(_tx_net) and bool(_mtx_net)\n'
  '    _fut_half = sorted(dk for dk, v in fut_net.items() if v is None)\n'),
 ('        agg = {}\n'
  '        _pcr_bad, _opt_bad = set(), set()   # DH-LI-OI-COERCE：該日 PCR／外(選) 含 NaN／缺欄\n'
  '        for _, row in df_txo.iterrows():\n',
  '        agg = {}\n        for _, row in df_txo.iterrows():\n'),
 ('            ii  = str(row.get("institutional_investors", ""))\n'
  '            loV = _oi_int(row.get("long_open_interest_balance_volume"))\n'
  '            shV = _oi_int(row.get("short_open_interest_balance_volume"))\n'
  '            loA = _oi_num(row.get("long_open_interest_balance_amount"))\n'
  '            shA = _oi_num(row.get("short_open_interest_balance_amount"))\n'
  '            ext = ("外資" in ii) and ("自營" not in ii)\n',
  '            ii  = str(row.get("institutional_investors", ""))\n'
  '            loV = int(pd.to_numeric(row.get("long_open_interest_balance_volume",  0), errors="coerce") or '
  '0)\n'
  '            shV = int(pd.to_numeric(row.get("short_open_interest_balance_volume", 0), errors="coerce") or '
  '0)\n'
  '            loA = float(pd.to_numeric(row.get("long_open_interest_balance_amount",  0), errors="coerce") '
  'or 0)\n'
  '            shA = float(pd.to_numeric(row.get("short_open_interest_balance_amount", 0), errors="coerce") '
  'or 0)\n'
  '            ext = ("外資" in ii) and ("自營" not in ii)\n'),
 ('            ext = ("外資" in ii) and ("自營" not in ii)\n'
  '            if "買權" in cp or "賣權" in cp:\n'
  '                # DH-LI-OI-COERCE：NaN／缺欄 ⇒ 該日對應指標缺值（PCR 用口數；外(選) 只用外資列的金額），不補 0\n'
  '                if loV is None or shV is None:\n'
  '                    _pcr_bad.add(dk)\n'
  '                if ext and (loA is None or shA is None):\n'
  '                    _opt_bad.add(dk)\n'
  '            if "買權" in cp:\n',
  '            ext = ("外資" in ii) and ("自營" not in ii)\n            if "買權" in cp:\n'),
 ('            if "買權" in cp:\n'
  '                if loV is not None and shV is not None: b["callV"] += loV + shV\n'
  '                if ext and loA is not None and shA is not None: b["extBC"] += loA; b["extSC"] += shA\n'
  '            elif "賣權" in cp:\n',
  '            if "買權" in cp:\n'
  '                b["callV"] += loV + shV\n'
  '                if ext: b["extBC"] += loA; b["extSC"] += shA\n'
  '            elif "賣權" in cp:\n'),
 ('            elif "賣權" in cp:\n'
  '                if loV is not None and shV is not None: b["putV"]  += loV + shV\n'
  '                if ext and loA is not None and shA is not None: b["extBP"] += loA; b["extSP"] += shA\n'
  '        for dk, b in agg.items():\n',
  '            elif "賣權" in cp:\n'
  '                b["putV"]  += loV + shV\n'
  '                if ext: b["extBP"] += loA; b["extSP"] += shA\n'
  '        for dk, b in agg.items():\n'),
 ('        for dk, b in agg.items():\n'
  '            if b["callV"] > 0 and dk not in _pcr_bad:\n'
  '                pcr_dict[dk] = round(b["putV"] / b["callV"] * 100, 1)\n',
  '        for dk, b in agg.items():\n'
  '            if b["callV"] > 0:\n'
  '                pcr_dict[dk] = round(b["putV"] / b["callV"] * 100, 1)\n'),
 ('                pcr_src[dk] = PCR_SRC_FINMIND_EST\n'
  '            if dk not in _opt_bad:\n'
  '                opt_dict[dk] = round((b["extBC"] - b["extSC"] - b["extBP"] + b["extSP"]) / 10)\n'
  '        if _pcr_bad or _opt_bad:\n'
  '            _oi_any_bad = True\n'
  '            print(f"[LI-v8] ⚠️ TXO 含 NaN／缺欄:PCR 缺值 {len(_pcr_bad)} 天、外(選) 缺值 {len(_opt_bad)} 天(不補 0)")\n'
  '        print(f"[LI-v8] PCR(FinMind估算)={len(pcr_dict)} 天  外(選)={len(opt_dict)} 天")\n',
  '                pcr_src[dk] = PCR_SRC_FINMIND_EST\n'
  '            opt_dict[dk] = round((b["extBC"] - b["extSC"] - b["extBP"] + b["extSP"]) / 10)\n'
  '        print(f"[LI-v8] PCR(FinMind估算)={len(pcr_dict)} 天  外(選)={len(opt_dict)} 天")\n'),
 ('            # taifex_mtx_data returns (leek, total_oi) or just leek\n'
  '            _TAIFEX_OI_TL.bad_day = None\n'
  '            _mtx_result = taifex_mtx_data(_td)\n',
  '            # taifex_mtx_data returns (leek, total_oi) or just leek\n'
  '            _mtx_result = taifex_mtx_data(_td)\n'),
 ('            _mtx_result = taifex_mtx_data(_td)\n'
  "            if getattr(_TAIFEX_OI_TL, 'bad_day', None) == _td:\n"
  '                _oi_any_bad = True   # DH-LI-OI-COERCE：TAIFEX 韭菜備援壞日 ⇒ 本次結果不寫 pkl\n'
  '            if isinstance(_mtx_result, tuple) and len(_mtx_result) == 2:\n',
  '            _mtx_result = taifex_mtx_data(_td)\n'
  '            if isinstance(_mtx_result, tuple) and len(_mtx_result) == 2:\n'),
 ('                _inst_l = _inst_s = 0\n'
  '                _leek_bad = False\n'
  '                if _m_inst is not None:\n',
  '                _inst_l = _inst_s = 0\n                if _m_inst is not None:\n'),
 ('                    for _, _mr in _mtx_d[_m_inst].iterrows():\n'
  '                        _l1 = _oi_int(_mr.get("long_open_interest_balance_volume"))\n'
  '                        _s1 = _oi_int(_mr.get("short_open_interest_balance_volume"))\n'
  '                        if _l1 is None or _s1 is None:          # DH-LI-OI-COERCE：NaN／缺欄 ⇒ 該日韭菜比缺值，不補 0\n'
  '                            _leek_bad = True\n'
  '                            _oi_any_bad = True\n'
  '                            continue\n'
  '                        _inst_l += _l1\n'
  '                        _inst_s += _s1\n'
  '                _inst_total = _inst_l + _inst_s\n',
  '                    for _, _mr in _mtx_d[_m_inst].iterrows():\n'
  '                        _inst_l += int(pd.to_numeric(_mr.get("long_open_interest_balance_volume",0), '
  'errors="coerce") or 0)\n'
  '                        _inst_s += int(pd.to_numeric(_mr.get("short_open_interest_balance_volume",0), '
  'errors="coerce") or 0)\n'
  '                _inst_total = _inst_l + _inst_s\n'),
 ('                _inst_total = _inst_l + _inst_s\n'
  '                if _inst_total > 0 and not _leek_bad:\n'
  '                    # 法人淨空比（方向指標，非精確韭菜指數）\n',
  '                _inst_total = _inst_l + _inst_s\n'
  '                if _inst_total > 0:\n'
  '                    # 法人淨空比（方向指標，非精確韭菜指數）\n'),
 ('        print("[LI-v8] ⚠️ 外資期貨 TX／MTX 任一支整體未取得 → 本次結果不寫快取")\n'
  '    if _fm_ok and _fut_complete and _oi_any_bad:\n'
  '        print("[LI-v8] ⚠️ 未平倉欄含 NaN／缺欄壞日 → 本次結果不寫快取(DEC-038 類1)")\n'
  '    if _fm_ok and _fut_complete and not _oi_any_bad:\n'
  '        try:\n',
  '        print("[LI-v8] ⚠️ 外資期貨 TX／MTX 任一支整體未取得 → 本次結果不寫快取")\n'
  '    if _fm_ok and _fut_complete:\n'
  '        try:\n'))

def oi_coerce_revert_for(file_path, code: str) -> str:
    import pathlib
    p = pathlib.Path(file_path)
    rel = p.as_posix() if not p.is_absolute() else p.resolve().relative_to(pathlib.Path(__file__).resolve().parents[1]).as_posix()
    if rel != _LI_REL:
        return code
    # W-DH-LI-OI-TXO-FILL0（有意識的接鏈）：最新一批先換回（只套一次；不動本表與 OI_COERCE_BASE_SHA）。
    from tests.test_txo_fill0_revert_chain import txo_fill0_revert_for
    code = txo_fill0_revert_for(rel, code)
    counts = [code.count(new) for new, _old in OI_COERCE_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} DH-LI-OI-COERCE 還原組錨點漂移 {counts}"
    for new, old in OI_COERCE_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_oi_coerce_revert_is_exact_base_source():
    import hashlib
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / _LI_REL).read_text(encoding='utf-8')
    once = oi_coerce_revert_for(_LI_REL, src)
    assert hashlib.sha256(once.encode('utf-8')).hexdigest() == OI_COERCE_BASE_SHA
    assert oi_coerce_revert_for(_LI_REL, once) == once


def test_negative_control_wrong_revert_pairs_turn_c1_chain_red(monkeypatch):
    """還原組故意寫錯（把某組 old 改壞）⇒ c1 鏈的「還原體 ＝ 基底 sha」必紅（守衛有咬合力）。"""
    import hashlib
    import pathlib
    import tests.test_c1_observability as C1
    bad = tuple((n, o + '# 故意寫錯\n') if i == 0 else (n, o) for i, (n, o) in enumerate(OI_COERCE_REVERT_PAIRS))
    monkeypatch.setitem(globals(), 'OI_COERCE_REVERT_PAIRS', bad)
    src = (pathlib.Path(__file__).resolve().parents[1] / _LI_REL).read_text(encoding='utf-8')
    try:
        code = C1.c1_revert_for(_LI_REL, src)
    except AssertionError:
        return                      # 錨點漂移斷言先紅 ＝ 鏈轉紅
    assert hashlib.sha256(code.encode('utf-8')).hexdigest() != C1.C1_BASE_SHA[_LI_REL]
