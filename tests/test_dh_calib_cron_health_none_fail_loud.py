"""DH-CALIB-CRON：季度校準 cron 在 health 全為 None 時不得產出「無需調整」（§1 Fail Loud）。

缺陷：`BREADTH_PROXY_SCORING_ENABLED=False` 時線上 health 兩條腿缺 → `calc_traffic_light` 回 health=None；
回測列 `float(tl.get('health') or 0)` 當 0 → 校準在「全 0／全 ⬜」上空轉，proposal 寫「✅ 無需調整」、自動 PR 看似健康。
本修正：health 全 None → walk_forward 回 error＋health_unavailable、不寫 proposal／JSON、main 非零退出；
部分 None 照實揭露天數（不擋、不自訂比例門檻）。不改 BREADTH 旗標、門檻值、workflow／cron。
"""
from __future__ import annotations

import json

import pandas as pd
import pytest

import scripts.calibrate_macro_traffic as C
from tests.fixtures.synthetic_twii import synthetic_twii_ohlcv


@pytest.fixture(scope="module")
def df():
    return synthetic_twii_ohlcv(n_days=500, seed=42)


def test_離線重現_現行旗標下合成資料health全None(df):
    """離線重現 BACKLOG 描述：現行 BREADTH_PROXY_SCORING_ENABLED=False 下，回測 health 全部無值。"""
    from shared import signal_thresholds as ST
    assert ST.BREADTH_PROXY_SCORING_ENABLED is False
    cache = C._backtest_with_inputs_cache(df)
    assert len(cache) > 240 and C._health_none_days(cache) == len(cache)


def test_全None_walk_forward回error且標health_unavailable(df):
    wf = C.walk_forward_validate(df, n_folds=4, h_default=35, s_default=4)
    assert wf.get("health_unavailable") is True and "health 全部無值" in wf["error"]
    assert wf["health_none_days"] == wf["n_cache"] and wf["recommended"] == (35, 4)


def test_全None_main不寫proposal不寫json_非零退出(df, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(C, "load_from_cache", lambda years=5: df)
    prop, js, rep = tmp_path / "P.md", tmp_path / "t.json", tmp_path / "R.md"
    rc = C.main(["--optimize", "--emit-json", str(js), "--emit-proposal", str(prop), "--output", str(rep)])
    out = capsys.readouterr().out
    assert rc == 1 and not prop.exists() and not js.exists()
    assert "無需調整" not in out and "health 全部無值" in out


def _fake_tl(health):
    def _f(mkt, jq, cl, li, **kw):
        return {"icon": "🟡", "regime": "neutral", "score": 3, "health": health}
    return _f


def test_負控_health有值時照舊產出無error(df, monkeypatch):
    """health 有值（偽造 calc_traffic_light）→ 不誤判為不可用，行為同修前（有 folds、無 error、無揭露行）。"""
    import src.compute.macro as M
    monkeypatch.setattr("src.compute.macro.macro_helpers.calc_traffic_light", _fake_tl(50.0))
    wf = C.walk_forward_validate(df, n_folds=4, h_default=35, s_default=4)
    assert "error" not in wf and wf["folds"] and wf["health_none_days"] == 0
    md = C.build_proposal_report(wf, df, mode="t", h_current=35, s_current=4)
    assert "health 無值天數" not in md


def test_部分None照實揭露天數不擋(df, monkeypatch):
    import src.compute.macro as M
    state = {"i": 0}

    def _f(mkt, jq, cl, li, **kw):
        state["i"] += 1
        return {"icon": "🟡", "regime": "neutral", "score": 3, "health": None if state["i"] % 10 == 0 else 50.0}
    monkeypatch.setattr("src.compute.macro.macro_helpers.calc_traffic_light", _f)
    wf = C.walk_forward_validate(df, n_folds=4, h_default=35, s_default=4)
    assert "error" not in wf and wf["folds"] and 0 < wf["health_none_days"] < wf["n_cache"]
    md = C.build_proposal_report(wf, df, mode="t", h_current=35, s_current=4)
    assert f"{wf['health_none_days']}/{wf['n_cache']} 日" in md
