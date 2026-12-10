"""S9 §10.3（GPT 2026-12-10 14:11Z）：缺技術資料／內部失敗不得標「已評、安全」。候選修正的離線負控（合成 K 線、零網路）。
範圍：加法式揭露（`evaluable`／`failed`／`tech_unevaluated`／`tech_failed`／`fully_evaluated`）；不改觸發規則、不改訊息文案（Copy Gate 另案）。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.compute.notify import watchlist_triggers as W
from src.compute.scoring import exit_signals as X


def _df(n: int, drift: float = -0.002, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 100 * np.cumprod(1 + drift + rng.normal(0, 0.0005, n))
    idx = pd.bdate_range("2025-01-01", periods=n)
    return pd.DataFrame({"date": idx, "open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                         "volume": 1000})


def test_compute_tech_bearish_existing_keys_unchanged_and_evaluable_added():
    r = X.compute_tech_bearish(_df(30))
    assert {"bearish", "reasons", "hits", "strong"} <= set(r)
    assert r["evaluable"] == {"ma5": True, "ma20": True, "ma60": False, "ma240": False, "weekly_macd": False}
    assert r["failed"] is False


@pytest.mark.parametrize("n,expect_unevaluated", [
    (21, ("ma60", "ma240", "weekly_macd")),
    (59, ("ma60", "ma240", "weekly_macd")),
    (70, ("ma240", "weekly_macd")),
    (239, ("weekly_macd",) if False else ("ma240",)),       # 239 根：年線差 1 根；週 MACD 需 ≥35 週（≈175 根）已足
])
def test_insufficient_history_is_listed_as_unevaluated_not_safe(n, expect_unevaluated):
    v = W.evaluate_ticker("2330", _df(n), name="x")
    assert v.evaluated and set(expect_unevaluated) <= set(v.tech_unevaluated)
    assert v.tech_unevaluated != () and not v.fully_evaluated        # 「無觸發」≠ 已評完沒事


def test_enough_history_and_no_signal_is_fully_evaluated():
    v = W.evaluate_ticker("2330", _df(300, drift=0.002), name="x")
    assert v.triggers == () and v.tech_unevaluated == () and not v.tech_failed and v.fully_evaluated


def test_real_bearish_still_fires_unchanged():
    v = W.evaluate_ticker("2330", _df(300, drift=-0.003), name="x")
    assert W.TRIGGER_TECH_BEARISH in v.triggers and v.fully_evaluated


def test_internal_failure_is_not_counted_as_evaluated_dimension(monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("boom")
    monkeypatch.setattr(X, "_ma", boom)
    r = X.compute_tech_bearish(_df(300))
    assert r["failed"] is True and r["bearish"] is False
    v = W.evaluate_ticker("2330", _df(300), name="x")
    assert v.tech_failed and v.evaluated_dims == 0 and not v.fully_evaluated
    assert v.exit_score is None                                    # 沒有任何已評維度 → 不給 0 分（不標安全）


def test_independent_valid_risk_retained_when_tech_failed(monkeypatch):
    df = _df(300, drift=-0.003)
    base = W.evaluate_ticker("2330", df, name="x")
    ma_cross_before = [t for t in base.triggers if t.startswith(W.TRIGGER_MA_CROSS)]
    monkeypatch.setattr(X, "_ma", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("boom")))
    v = W.evaluate_ticker("2330", df, name="x")
    assert [t for t in v.triggers if t.startswith(W.TRIGGER_MA_CROSS)] == ma_cross_before   # 均線跌破規則獨立保留


def test_default_skip_path_unchanged_under_min_bars():
    v = W.evaluate_ticker("2330", _df(20), name="x")
    assert v.skipped_reason is not None and not v.evaluated and not v.fully_evaluated
