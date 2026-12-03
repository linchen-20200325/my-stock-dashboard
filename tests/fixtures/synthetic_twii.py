"""tests/fixtures/synthetic_twii.py — 合成 ^TWII OHLCV（**僅測試可載入**）。

R23.177 永久 No-Fake／R23.180 S4-2 核准：原 `scripts/calibrate_macro_traffic.py::synthetic_twii_ohlcv`
（GBM 隨機漫步 + 注入急跌／強漲）搬到這裡。產品側（`scripts/`、`src/`、`shared/`、`app*.py`）
⛔ 不得 import 本檔（守衛：`tests/test_calibrate_no_synthetic_product.py`）；
本函式的輸出**不是**真實行情，只用於驗證 walk-forward／回測的程式邏輯（單調性、型別、越界守門）。
函式本體逐字搬移，未改任何參數、種子或演算法。
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def synthetic_twii_ohlcv(n_days: int = 500, seed: int = 42) -> pd.DataFrame:
    """合成 ^TWII OHLCV（**僅測試夾具**；產品腳本不得使用，亦不得作 proxy 不可達時的後備）。

    GBM + 加入 3 段明顯回撤 + 復甦循環，確保紅綠燈分佈不退化為單一色。
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2023-01-02", periods=n_days, freq="B")
    drift = 0.0003
    vol = 0.012
    rets = rng.normal(drift, vol, n_days)
    # 注入 3 段急跌（模擬 2024/04、2024/10、2025/03 修正）
    for crash_start, length in [(80, 15), (200, 20), (350, 18)]:
        if crash_start + length < n_days:
            rets[crash_start:crash_start + length] = rng.normal(
                -0.008, 0.018, length)
    # 注入 2 段強漲（模擬 AI 行情）
    for rally_start, length in [(120, 30), (260, 40)]:
        if rally_start + length < n_days:
            rets[rally_start:rally_start + length] = rng.normal(
                +0.006, 0.010, length)
    prices = 17000 * np.exp(np.cumsum(rets))
    high = prices * (1 + np.abs(rng.normal(0, 0.005, n_days)))
    low = prices * (1 - np.abs(rng.normal(0, 0.005, n_days)))
    op = prices * (1 + rng.normal(0, 0.003, n_days))
    vol_series = rng.lognormal(mean=20, sigma=0.3, size=n_days)
    return pd.DataFrame({
        "Open": op, "High": high, "Low": low, "Close": prices,
        "Volume": vol_series,
    }, index=dates)
