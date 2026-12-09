"""XV-M3-S1（40·§1.A-3 (a)(b)）：fetch_industry_category／fetch_bps_from_finmind／fetch_bps
「抓取失敗」不得被 st.cache_data 凍結 TTL_1DAY，且失敗後冷卻期內同鍵不重打上游。

只改「失敗」的快取／退避：回傳值（'' ／ 0.0）、型別、成功值、TTL 一律不變；
確定性結果（HTTP 200＋空 list、BPS 範圍外 0.0、yfinance 回空 .info）照舊快取。
負控：每個「失敗不入快取」案例旁都有對照案例（真空表仍快取），且可對修前 data_loader.py 重跑——
修前版本下失敗案例會失敗（見 PR 描述的負控紀錄）。
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import src.data.core.data_loader as DL


def _resp(status_code=200, payload=None):
    r = MagicMock()
    r.status_code = status_code
    r.json.return_value = payload if payload is not None else {'data': []}
    return r


def _bs_rows(equity=1_000_000_000, stock=100_000_000):
    return [
        {'date': '2026-03-31', 'type': 'TotalEquity', 'origin_name': '股東權益總額', 'value': str(equity)},
        {'date': '2026-03-31', 'type': 'CommonStock', 'origin_name': '普通股股本', 'value': str(stock)},
    ]


@pytest.fixture(autouse=True)
def _fresh(monkeypatch):
    """每案前後清快取＋退避；冷卻秒數預設 0（恢復案例才能立即重抓），冷卻案例自行設回正值。"""
    fns = (DL.fetch_industry_category, DL.fetch_bps_from_finmind, DL.fetch_bps)
    for f in fns:
        f.clear()
    for _n in ('_industry_fail_cooldown', '_bps_fm_fail_cooldown', '_bps_fail_cooldown'):
        if hasattr(DL, _n):   # 修前版本無此物件（負控重跑用）
            monkeypatch.setattr(getattr(DL, _n), 'seconds', 0.0)
    yield
    for f in fns:
        f.clear()


class _Seq:
    """requests.get 依序回應並計次。"""

    def __init__(self, *items):
        self.items, self.n = list(items), 0

    def __call__(self, *a, **k):
        it = self.items[min(self.n, len(self.items) - 1)]
        self.n += 1
        if isinstance(it, BaseException):
            raise it
        return it


IND_OK = _resp(200, {'status': 200, 'data': [{'industry_category': '半導體業'}]})


# ───────────────────────── fetch_industry_category ─────────────────────────
@pytest.mark.parametrize('bad', [
    _resp(500, {}), _resp(200, {'status': 402, 'msg': 'quota'}), ConnectionError('down')],
    ids=['http500', 'json402', 'exception'])
def test_industry_failure_not_cached_then_recovers(bad):
    seq = _Seq(bad, IND_OK)
    with patch('requests.get', seq):
        assert DL.fetch_industry_category('S1A1') == ''      # 失敗回傳值與修前相同
        assert DL.fetch_industry_category('S1A1') == '半導體業'  # 冷卻過後重抓成功，不是被凍結的 ''
    assert seq.n == 2


def test_industry_true_empty_still_cached_control():
    seq = _Seq(_resp(200, {'status': 200, 'data': []}), IND_OK)
    with patch('requests.get', seq):
        assert DL.fetch_industry_category('S1A2') == ''
        assert DL.fetch_industry_category('S1A2') == ''      # 確定性空表照常快取
    assert seq.n == 1


def test_industry_cooldown_blocks_refetch_and_other_symbol_unaffected(monkeypatch):
    monkeypatch.setattr(DL._industry_fail_cooldown, 'seconds', 180.0)
    seq = _Seq(_resp(500, {}), IND_OK)
    with patch('requests.get', seq):
        assert DL.fetch_industry_category('S1A3') == ''
        assert DL.fetch_industry_category('S1A3') == ''      # 冷卻期內：不重打上游
        assert seq.n == 1
        assert DL.fetch_industry_category('S1A3B') == '半導體業'  # 跨標的互不影響
    assert seq.n == 2


def test_industry_clear_resets_cooldown_and_cache(monkeypatch):
    monkeypatch.setattr(DL._industry_fail_cooldown, 'seconds', 180.0)
    seq = _Seq(_resp(500, {}), IND_OK)
    with patch('requests.get', seq):
        assert DL.fetch_industry_category('S1A4') == ''
        DL.fetch_industry_category.clear()
        assert DL.fetch_industry_category('S1A4') == '半導體業'
    assert seq.n == 2


# ───────────────────────── fetch_bps_from_finmind ─────────────────────────
@pytest.mark.parametrize('bad', [
    _resp(500, {}), _resp(200, {'status': 402}), TimeoutError('t')],
    ids=['http500', 'json402', 'exception'])
def test_bps_fm_failure_not_cached_then_recovers(bad):
    ok = _resp(200, {'status': 200, 'data': _bs_rows()})
    seq = _Seq(bad, ok)
    with patch('requests.get', seq):
        assert DL.fetch_bps_from_finmind('S1B1') == 0.0
        assert DL.fetch_bps_from_finmind('S1B1') == pytest.approx(100.0)   # 1e9 / (1e8/10)
    assert seq.n == 2


def test_bps_fm_deterministic_zero_still_cached_control():
    """真空表與 BPS 範圍外 0.0 皆為確定性結果：照舊快取。"""
    ok = _resp(200, {'status': 200, 'data': _bs_rows()})
    seq = _Seq(_resp(200, {'status': 200, 'data': []}), ok)
    with patch('requests.get', seq):
        assert DL.fetch_bps_from_finmind('S1B2') == 0.0
        assert DL.fetch_bps_from_finmind('S1B2') == 0.0
    assert seq.n == 1
    oor = _resp(200, {'status': 200, 'data': _bs_rows(equity=1, stock=100_000_000)})  # BPS≈1e-7 < 0.1
    seq2 = _Seq(oor, ok)
    with patch('requests.get', seq2):
        assert DL.fetch_bps_from_finmind('S1B3') == 0.0
        assert DL.fetch_bps_from_finmind('S1B3') == 0.0
    assert seq2.n == 1


def test_bps_fm_cooldown_blocks_refetch(monkeypatch):
    monkeypatch.setattr(DL._bps_fm_fail_cooldown, 'seconds', 180.0)
    seq = _Seq(_resp(500, {}), _resp(200, {'status': 200, 'data': _bs_rows()}))
    with patch('requests.get', seq):
        assert DL.fetch_bps_from_finmind('S1B4') == 0.0
        assert DL.fetch_bps_from_finmind('S1B4') == 0.0
    assert seq.n == 1


# ───────────────────────────────── fetch_bps ─────────────────────────────────
def _yf(info=None, exc=None):
    t = MagicMock()
    if exc is not None:
        type(t).info = property(lambda self: (_ for _ in ()).throw(exc))
    else:
        t.info = info if info is not None else {}
    return t


def test_fetch_bps_finmind_failed_and_yf_empty_not_cached():
    ok = _resp(200, {'status': 200, 'data': _bs_rows()})
    seq = _Seq(_resp(500, {}), ok)
    with patch('requests.get', seq), patch('yfinance.Ticker', return_value=_yf({})):
        assert DL.fetch_bps('S1C1') == 0.0
        assert DL.fetch_bps('S1C1') == pytest.approx(100.0)   # 恢復後取得真值，非凍結 0.0


def test_fetch_bps_yf_exception_not_cached():
    """FinMind 確定回空（快取）＋ yfinance 拋例外 → 最終 0.0 為失敗，不入 fetch_bps 快取；yfinance 恢復後取得真值。"""
    seq = _Seq(_resp(200, {'status': 200, 'data': []}))
    boom, good = _yf(exc=RuntimeError('x')), _yf({'bookValue': 77.0})
    with patch('requests.get', seq), patch('yfinance.Ticker', side_effect=[boom, boom, good]):
        assert DL.fetch_bps('S1C2') == 0.0
        assert DL.fetch_bps('S1C2') == 77.0


def test_fetch_bps_true_empty_everywhere_still_cached_control():
    seq = _Seq(_resp(200, {'status': 200, 'data': []}), _resp(200, {'status': 200, 'data': _bs_rows()}))
    with patch('requests.get', seq), patch('yfinance.Ticker', return_value=_yf({})):
        assert DL.fetch_bps('S1C3') == 0.0
        assert DL.fetch_bps('S1C3') == 0.0                    # FinMind 確定回空＋yfinance 空 → 確定性，快取
    assert seq.n == 1


def test_fetch_bps_finmind_failed_but_yf_value_is_cached():
    seq = _Seq(_resp(500, {}))
    with patch('requests.get', seq), patch('yfinance.Ticker', return_value=_yf({'bookValue': 88.5})):
        assert DL.fetch_bps('S1C4') == 88.5
        assert DL.fetch_bps('S1C4') == 88.5                   # 有真值就是成功，照常快取
    assert seq.n == 1


def test_fetch_bps_cooldown_blocks_refetch(monkeypatch):
    monkeypatch.setattr(DL._bps_fail_cooldown, 'seconds', 180.0)
    monkeypatch.setattr(DL._bps_fm_fail_cooldown, 'seconds', 180.0)
    seq = _Seq(_resp(500, {}))
    with patch('requests.get', seq), patch('yfinance.Ticker', return_value=_yf({})):
        assert DL.fetch_bps('S1C5') == 0.0
        assert DL.fetch_bps('S1C5') == 0.0
    assert seq.n == 1
