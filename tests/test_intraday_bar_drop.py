"""tests/test_intraday_bar_drop.py — DH-INTRADAY-BAR-VIX-BIAS-MA5：台股盤中進行中日 K 棒不入 BIAS240／MA5。

helper `drop_in_progress_tw_bar`（L2 純函式）＋兩個套用點（`get_market_assessment` 入口、`compute_twii_bias(bar_filter=)`）。
時間一律注入（不依賴系統時鐘）。
"""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from src.compute.macro import intraday_bar as ib
from src.compute.macro.intraday_bar import drop_in_progress_tw_bar

U = timezone.utc


def _df(last_day: str, n: int = 300, last_close: float = 21000.0, partial: float | None = None):
    idx = pd.bdate_range(end=last_day, periods=n)
    close = np.full(n, 20000.0) + np.arange(n) * 4.0  # 溫和上升，最後一完整日約 21196
    close[-1] = last_close if partial is None else partial
    return pd.DataFrame({"Close": close, "Volume": np.full(n, 1e9)}, index=idx)


# ── helper ────────────────────────────────────────────────────────────────
def test_drops_unclosed_today_bar_intraday():
    df = _df("2026-12-10")
    out = drop_in_progress_tw_bar(df, datetime(2026, 12, 10, 3, 0, tzinfo=U))  # 台北 11:00
    assert len(out) == len(df) - 1 and out.index[-1] == pd.Timestamp("2026-12-09")


@pytest.mark.parametrize("hh,mm,keep", [(5, 29, False), (5, 30, True), (7, 0, True)])
def test_close_boundary_1330_taipei(hh, mm, keep):
    df = _df("2026-12-10")
    out = drop_in_progress_tw_bar(df, datetime(2026, 12, 10, hh, mm, tzinfo=U))
    assert (out is df) if keep else (len(out) == len(df) - 1)


@pytest.mark.parametrize("hh", [16, 20, 23])
def test_taipei_cross_day_utc_1600_to_2400_keeps_closed_bar(hh):
    """UTC 16:00–24:00 台北已是次日：當日（已收盤）棒必須保留（美股版 `.date()` 比對會誤丟）。"""
    df = _df("2026-12-10")
    assert drop_in_progress_tw_bar(df, datetime(2026, 12, 10, hh, 0, tzinfo=U)) is df


def test_weekend_no_in_progress_bar_kept():
    df = _df("2026-12-11")  # 週五最後一棒
    assert drop_in_progress_tw_bar(df, datetime(2026, 12, 12, 3, 0, tzinfo=U)) is df  # 週六
    assert drop_in_progress_tw_bar(df, datetime(2026, 12, 13, 3, 0, tzinfo=U)) is df  # 週日


def test_non_trading_weekday_last_bar_older_kept():
    df = _df("2026-12-09")  # 12/10 休市：沒有今日棒
    assert drop_in_progress_tw_bar(df, datetime(2026, 12, 10, 3, 0, tzinfo=U)) is df


def test_empty_none_single_row():
    assert drop_in_progress_tw_bar(None) is None
    e = pd.DataFrame({"Close": []})
    assert drop_in_progress_tw_bar(e) is e
    one = _df("2026-12-10", n=1)
    out = drop_in_progress_tw_bar(one, datetime(2026, 12, 10, 3, 0, tzinfo=U))
    assert len(out) == 0  # 只有一根且未收：丟（呼叫端走既有「資料不足」路徑，不猜）


def test_naive_now_raises():
    with pytest.raises(ValueError):
        drop_in_progress_tw_bar(_df("2026-12-10"), datetime(2026, 12, 10, 3, 0))


def test_non_date_index_returned_unchanged():
    df = pd.DataFrame({"Close": [1.0, 2.0]}, index=["a", "b"])
    assert drop_in_progress_tw_bar(df, datetime(2026, 12, 10, 3, 0, tzinfo=U)) is df


def test_tz_aware_index_converted_to_taipei():
    df = _df("2026-12-10")
    df.index = df.index.tz_localize("Asia/Taipei")
    out = drop_in_progress_tw_bar(df, datetime(2026, 12, 10, 3, 0, tzinfo=U))
    assert len(out) == len(df) - 1


def test_does_not_mutate_input_and_log_has_no_prices(capsys):
    df = _df("2026-12-10", partial=12345.678)
    before = df.copy()
    drop_in_progress_tw_bar(df, datetime(2026, 12, 10, 3, 0, tzinfo=U))
    pd.testing.assert_frame_equal(df, before)
    out = capsys.readouterr().out
    assert "2026-12-10" in out and "12345" not in out


# ── 套用點 ─────────────────────────────────────────────────────────────────
_REAL = drop_in_progress_tw_bar


def _freeze(monkeypatch, now):
    monkeypatch.setattr(ib, "drop_in_progress_tw_bar", lambda d, now_utc=None: _REAL(d, now))


def test_market_assessment_uses_last_complete_day_intraday(monkeypatch):
    """合成前後對照：盤中暫跌 −1.5% 的進行中棒不得翻轉『指數跌破MA5』、as_of 回到上一完整日。"""
    from src.services.market_strategy import get_market_assessment
    prev = 20000.0 + 298 * 4.0
    df = _df("2026-12-10", partial=prev * 0.985)
    _freeze(monkeypatch, datetime(2026, 12, 10, 3, 0, tzinfo=U))
    r = get_market_assessment(df, foreign_net_unobserved=True)
    assert r["index_as_of"] == "2026-12-09" and r["index_below_ma5"] is False
    # 負對照：不套用（收盤後）→ 進行中棒當收盤算入，旗標翻轉
    _freeze(monkeypatch, datetime(2026, 12, 10, 8, 0, tzinfo=U))
    r2 = get_market_assessment(df, foreign_net_unobserved=True)
    assert r2["index_as_of"] == "2026-12-10" and r2["index_below_ma5"] is True


def test_market_assessment_post_close_unchanged_vs_no_filter(monkeypatch):
    from src.services.market_strategy import get_market_assessment
    df = _df("2026-12-10")
    _freeze(monkeypatch, datetime(2026, 12, 10, 8, 0, tzinfo=U))
    a = get_market_assessment(df, foreign_net_unobserved=True)
    monkeypatch.setattr(ib, "drop_in_progress_tw_bar", lambda d, now_utc=None: d)
    assert a == get_market_assessment(df, foreign_net_unobserved=True)


def test_compute_twii_bias_bar_filter_intraday(monkeypatch):
    from src.data.macro import macro_snapshot as ms
    df = _df("2026-12-10", partial=19000.0)
    flt = lambda d: drop_in_progress_tw_bar(d, datetime(2026, 12, 10, 3, 0, tzinfo=U))  # noqa: E731
    with_bar = ms.compute_twii_bias(df)
    without = ms.compute_twii_bias(df, bar_filter=flt)
    assert with_bar["bias_240"] < without["bias_240"]  # 暫跌價不再拉低乖離
    assert without["bias_240"] == ms.compute_twii_bias(df.iloc[:-1])["bias_240"]


def test_compute_twii_bias_default_none_identical():
    from src.data.macro import macro_snapshot as ms
    df = _df("2026-12-10")
    assert ms.compute_twii_bias(df) == ms.compute_twii_bias(df, bar_filter=None)


def test_compute_twii_bias_2y_fallback_also_filtered(monkeypatch):
    from src.data.macro import macro_snapshot as ms
    short = _df("2026-12-10", n=100)
    full = _df("2026-12-10", n=300, partial=19000.0)
    monkeypatch.setattr(ms, "fetch_twii_2y_for_ma240", lambda: full)
    flt = lambda d: drop_in_progress_tw_bar(d, datetime(2026, 12, 10, 3, 0, tzinfo=U))  # noqa: E731
    got = ms.compute_twii_bias(short, bar_filter=flt)
    assert got["bias_240"] == ms.compute_twii_bias(full.iloc[:-1])["bias_240"]


def test_orchestrator_injects_filter():
    import inspect

    from src.services import macro_trio_orchestrator as m
    assert "bar_filter=drop_in_progress_tw_bar" in inspect.getsource(m)


def test_l1_does_not_import_l2_intraday():
    import inspect

    from src.data.macro import macro_snapshot as ms
    assert "intraday_bar" not in inspect.getsource(ms).replace("# DH-INTRADAY", "").split("def compute_twii_bias")[0]
