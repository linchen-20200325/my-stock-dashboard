"""T12：ETF 折溢價「舊值冒充現值」守衛（§40 §1 Fail Loud）。

T12-b 路徑 A（TWSE 同日折溢價列）與 T12-c 路徑 0（官方 MIS）原本不檢查資料日，
10 日前的列／缺日期的官方值都會被當現值回傳；T12-e `_PREV_BD` 原用容器本地 date.today()（UTC），
UTC 16:00–24:00（台北隔日）時落後一天。
"""
from __future__ import annotations

import datetime

import pandas as pd
import pytest

import src.compute.etf.etf_calc as ec

D = datetime.date


@pytest.fixture(autouse=True)
def _no_official(monkeypatch):
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', lambda *a, **k: None)


def _today(monkeypatch, d):
    monkeypatch.setattr(ec, '_tpe_today', lambda: d)


def _hist_a(dates, prem=-0.12, nav=100.0, price=99.88):
    return pd.DataFrame({'date': [d.strftime('%Y-%m-%d') for d in dates],
                         'nav': [nav] * len(dates),
                         'premium_pct': [prem] * len(dates),
                         'price': [price] * len(dates)})


# ── T12-b 路徑 A ──────────────────────────────────────────────
def test_path_a_ten_days_old_row_is_stale(monkeypatch):
    now = D(2026, 12, 14)  # 週一；前一營業日 = 12-11
    _today(monkeypatch, now)
    monkeypatch.setattr(ec, 'fetch_etf_nav_history',
                        lambda *a, **k: _hist_a([now - datetime.timedelta(days=10)]))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] is None and out['stale_nav'] is True
    assert out['nav_date'] == D(2026, 12, 4)


def test_path_a_fresh_row_passes_and_returns_data_date(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_nav_history',
                        lambda *a, **k: _hist_a([D(2026, 12, 11)]))  # = 前一營業日 → 通過
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] == pytest.approx(-0.12)
    assert out['data_date'] == D(2026, 12, 11)


def test_path_a_unparseable_date_not_returned_as_current(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = _hist_a([D(2026, 12, 11)])
    h['date'] = ['not-a-date']
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out.get('premium_pct') is None


# ── T12-c 路徑 0 ──────────────────────────────────────────────
def _off(**kw):
    base = {'nav': 100.0, 'price': 100.1, 'premium_pct': 0.1, 'source': 'TWSE-MIS:all_etf'}
    base.update(kw)
    return lambda *a, **k: dict(base)


def test_path0_missing_data_date_not_returned(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off())
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: pd.DataFrame())
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out.get('premium_pct') is None  # 走 NAV 鏈，鏈空 → N/A，不回官方現值


def test_path0_old_data_date_is_stale(monkeypatch):
    _today(monkeypatch, D(2026, 11, 3))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/11/01'))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] is None and out['stale_nav'] is True
    assert out['nav_date'] == D(2026, 11, 1)


@pytest.mark.parametrize('raw', ['2026/12/11', '20261211', '2026-12-11'])
def test_path0_fresh_date_formats_pass(monkeypatch, raw):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date=raw))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] == pytest.approx(0.1) and out['data_date'] == raw


# ── T12-e 台北日 ──────────────────────────────────────────────
def test_tpe_today_uses_taipei_not_utc(monkeypatch):
    import shared.macro_compute as mc
    _utc = datetime.timezone.utc
    fixed = datetime.datetime(2026, 12, 15, 18, 0, tzinfo=_utc)  # 台北 12-16 02:00

    class _DT(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)
    monkeypatch.setattr(mc.datetime, 'datetime', _DT)
    assert ec._tpe_today() == D(2026, 12, 16)


def test_utc_late_evening_old_data_blocked_but_utc_day_would_pass(monkeypatch):
    """UTC 12-15 18:00＝台北 12-16 02:00；前一營業日=12-15；資料停 12-14 → 須擋。
    （改前用 UTC 日 12-15 → _PREV_BD=12-12（週五）→ 12-14 放行。）"""
    _today(monkeypatch, D(2026, 12, 16))
    monkeypatch.setattr(ec, 'fetch_etf_nav_history',
                        lambda *a, **k: _hist_a([D(2026, 12, 14)]))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] is None and out['stale_nav'] is True
    # 對照：台北日同 UTC 日（UTC 00:00–08:00 區間）→ 行為不變，12-14 為前一營業日 → 通過
    _today(monkeypatch, D(2026, 12, 15))
    out2 = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out2['premium_pct'] == pytest.approx(-0.12)


def test_parse_data_date_edge():
    assert ec._parse_data_date(None) is None
    assert ec._parse_data_date('') is None
    assert ec._parse_data_date('abc') is None
    assert ec._parse_data_date(float('nan')) is None
    assert ec._parse_data_date(pd.Timestamp('2026-12-11')) == D(2026, 12, 11)


# ── T12-a source 純新增鍵 ─────────────────────────────────────
def test_source_path0_from_official(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/12/11'))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['source'] == 'TWSE-MIS:all_etf'


def test_source_path_a_from_hist(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = _hist_a([D(2026, 12, 10), D(2026, 12, 11)])
    h['source'] = ['X:old', 'TWSE:OpenAPI:ETF:t']
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['source'] == 'TWSE:OpenAPI:ETF:t'  # 取資料日對應列，非第一列


def test_source_path_b_joined_and_absent_column(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = pd.DataFrame({'date': ['2026-12-11'], 'nav': [100.0], 'source': ['FinMind:TaiwanETFNetAssetValue']})
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    df = pd.DataFrame({'Close': [100.2]}, index=pd.to_datetime(['2026-12-11']))
    out = ec.calc_premium_discount({}, df, '0050.TW')
    assert out['premium_pct'] is not None
    assert out['source'] == 'FinMind:TaiwanETFNetAssetValue'
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h.drop(columns='source'))
    out2 = ec.calc_premium_discount({}, df, '0050.TW')
    assert 'source' not in out2 and out2['premium_pct'] is not None  # 無來源欄不猜


def test_source_path_b2_holiday_fallback(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = pd.DataFrame({'date': ['2026-12-12'], 'nav': [100.0], 'source': ['Goodinfo:StockDetail']})
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    df = pd.DataFrame({'Close': [100.2]}, index=pd.to_datetime(['2026-12-11']))
    out = ec.calc_premium_discount({}, df, '0050.TW')
    assert out['premium_pct'] is not None and out['source'] == 'Goodinfo:StockDetail'


# ── D1 S-1／O1 S1：路徑 0 缺鍵／垃圾 data_date → 落 NAV 鏈，須取鏈上 A 值（非官方值、非 N/A）────────
@pytest.mark.parametrize('kw', [{}, {'data_date': 'garbage'}, {'data_date': ''}, {'data_date': None}])
def test_path0_missing_or_garbage_date_falls_to_chain_and_takes_path_a_value(monkeypatch, kw):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(premium_pct=0.9, **kw))
    h = _hist_a([D(2026, 12, 11)], prem=-0.12)
    h['source'] = ['TWSE:OpenAPI:ETF:t']
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] == pytest.approx(-0.12)       # 鏈上 A 值，不是官方 0.9，也不是 N/A
    assert out['data_date'] == D(2026, 12, 11)
    assert out['source'] == 'TWSE:OpenAPI:ETF:t'


# ── O1 N1：stale 回傳亦帶 source ─────────────────────────────────
def test_stale_returns_carry_source(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/11/01'))
    out0 = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out0['stale_nav'] is True and out0['source'] == 'TWSE-MIS:all_etf'
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', lambda *a, **k: None)
    h = _hist_a([D(2026, 12, 1)])
    h['source'] = ['TWSE:OpenAPI:ETF:t']
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    outa = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert outa['stale_nav'] is True and outa['source'] == 'TWSE:OpenAPI:ETF:t'


# ── D1 S-2：未來日（> 台北今日）一律不採用，路徑 0／A／B／B2 一致 fail-closed ────
FUT = D(2026, 12, 19)   # T+5（T＝2026-12-14）


def test_future_date_path0_not_adopted(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/12/19'))
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: pd.DataFrame())
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out.get('premium_pct') is None


def test_future_date_path_a_not_adopted(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: _hist_a([FUT]))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out.get('premium_pct') is None


def test_future_date_path_b_stale(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = pd.DataFrame({'date': [FUT.strftime('%Y-%m-%d')], 'nav': [100.0]})
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    df = pd.DataFrame({'Close': [100.2]}, index=pd.to_datetime([FUT.strftime('%Y-%m-%d')]))
    out = ec.calc_premium_discount({}, df, '0050.TW')
    assert out['premium_pct'] is None and out['stale_nav'] is True
    assert out['nav_date'] == FUT


def test_future_date_path_b2_stale(monkeypatch):
    _today(monkeypatch, D(2026, 12, 14))
    h = pd.DataFrame({'date': [FUT.strftime('%Y-%m-%d')], 'nav': [100.0]})
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: h)
    df = pd.DataFrame({'Close': [100.2]}, index=pd.to_datetime(['2026-12-14']))  # 無同日 → B2
    out = ec.calc_premium_discount({}, df, '0050.TW')
    assert out['premium_pct'] is None and out['stale_nav'] is True


def test_today_and_prev_bd_still_accepted(monkeypatch):
    """對照：T、前一營業日仍通過（不誤擋）。"""
    _today(monkeypatch, D(2026, 12, 14))
    for d in (D(2026, 12, 14), D(2026, 12, 11)):
        monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, _d=d, **k: _hist_a([_d]))
        assert ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')['premium_pct'] == pytest.approx(-0.12)


# ── D1 SHOULD-1′：資料日＝台北今日 T → 放行（`>`≠`>=`）；含 UTC 日≠台北日 ────────
def _freeze_utc(monkeypatch, y, m, d, hh):
    import shared.macro_compute as mc
    fixed = datetime.datetime(y, m, d, hh, 0, tzinfo=datetime.timezone.utc)

    class _DT(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed.astimezone(tz) if tz else fixed.replace(tzinfo=None)
    monkeypatch.setattr(mc.datetime, 'datetime', _DT)


def test_path0_data_date_equal_taipei_today_passes_when_utc_day_differs(monkeypatch):
    _freeze_utc(monkeypatch, 2026, 12, 15, 18)          # UTC 12-15 18:00＝台北 12-16 02:00（T＝12-16）
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/12/16'))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] == pytest.approx(0.1) and out['data_date'] == '2026/12/16'
    monkeypatch.setattr(ec, 'fetch_etf_official_premium', _off(data_date='2026/12/17'))   # T+1 → 不採用
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: pd.DataFrame())
    assert ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW').get('premium_pct') is None


def test_path_a_date_equal_taipei_today_passes_when_utc_day_differs(monkeypatch):
    _freeze_utc(monkeypatch, 2026, 12, 15, 18)
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: _hist_a([D(2026, 12, 16)]))
    out = ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW')
    assert out['premium_pct'] == pytest.approx(-0.12) and out['data_date'] == D(2026, 12, 16)
    monkeypatch.setattr(ec, 'fetch_etf_nav_history', lambda *a, **k: _hist_a([D(2026, 12, 17)]))
    assert ec.calc_premium_discount({}, pd.DataFrame(), '0050.TW').get('premium_pct') is None
