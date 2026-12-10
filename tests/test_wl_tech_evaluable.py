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
    (239, ("ma240",)),       # 239 根：年線差 1 根；週 MACD 需 ≥35 週（≈175 根）已足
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


# ── consumer 負控：exit_score=None 不崩潰、不被當 0、不印「三維出場」（AI2 補項）──────
def _scan_with(*verdicts):
    return W.ScanResult(verdicts=tuple(verdicts), data_dates=("2026-12-10",))


def test_consumers_handle_none_exit_score_without_crash_or_zero_semantics(monkeypatch):
    from src.compute.notify.watchlist_message import format_quiet_health_check, format_watchlist_alert
    monkeypatch.setattr(X, "_ma", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("boom")))
    v_failed = W.evaluate_ticker("2330", _df(300, drift=-0.003), name="甲")          # 均線跌破仍觸發；技術失敗 → score None
    assert v_failed.tech_failed and v_failed.exit_score is None
    scan = _scan_with(v_failed)
    alert = format_watchlist_alert(scan, as_of="2026-12-10")
    assert isinstance(alert, str) and "三維出場" not in alert                       # score=None 不印三維出場行（不當 0 分）
    assert isinstance(format_quiet_health_check(scan, as_of="2026-12-10"), str)
    # 無任何觸發的 failed 標的：健康檢查不得崩潰
    monkeypatch.undo()
    monkeypatch.setattr(X, "_ma", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("boom")))
    v_quiet = W.evaluate_ticker("2317", _df(300, drift=0.002), name="乙")
    assert isinstance(format_quiet_health_check(_scan_with(v_quiet), as_of="2026-12-10"), str)


def test_exit_score_consumers_are_only_the_none_guarded_message_line():
    """src 內 `exit_score` 的讀取點只有 watchlist_message 的 `is not None` 防呆；無排序／比較（None 不會被當 0）。"""
    import pathlib
    import re
    readers = []
    for p in pathlib.Path("src").rglob("*.py"):
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"\.exit_score\b", line):
                readers.append((p.name, line.strip()))
    assert readers == [("watchlist_message.py", "if _v.exit_score is not None and _v.evaluated_dims < 3:")], readers
