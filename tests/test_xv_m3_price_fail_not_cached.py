"""XV-M3：價格那一腿「FinMind 抓取失敗＋Yahoo 回空」不得被當成確定性「❌ 查無資料」快取 1 小時。

修前：`_get_combined_data_body` 在 FinMind 價格 raw 回空（402／HTTP 錯誤／例外都被 `_fetch_finmind_price_raw`
吞成空表）且 Yahoo 也回空時 `return None, "❌ 查無資料", None`，該回傳值被 `st.cache_data` 快取 TTL_1HOUR
→ 來源恢復後最長 1 小時仍回「查無資料」。修後：只有「FinMind 確定失敗」那一種改走 `_CachedFailure`
（不入快取、冷卻期內同鍵不重抓）；回傳值（文字、3-tuple）與修前逐字相同，**判定與文案不變**。
真空表（FinMind 200＋空 list、Yahoo 空）照舊快取。
"""
from __future__ import annotations

import pandas as pd
import pytest

import src.data.core.data_loader as DL
import tests.test_v2_silent_fail_b13_q5r2 as Q

chips_env = Q.chips_env
finmind = Q.finmind

_NO_DATA = (None, "❌ 查無資料", None)


def _yf_empty(*_a, **_k):
    return pd.DataFrame()


def _arm(chips_env, monkeypatch, fm):
    loader = chips_env(fm=fm, twse="none", tpex="none")
    monkeypatch.setattr(DL, "_yf_dl", _yf_empty)
    DL._combined_inst_fail_cooldown.clear() if hasattr(DL._combined_inst_fail_cooldown, "clear") else None
    return loader


def _count_upstream(monkeypatch):
    """計 FinMind raw 價格腿打了幾次上游（body 被 st.cache_data 包住，不能直接換掉它來計數）。"""
    calls = {"n": 0}
    real = DL._bps_dl

    def _wrapped():
        sess = real()
        orig_get = sess.get

        def _get(*a, **k):
            calls["n"] += 1
            return orig_get(*a, **k)
        sess.get = _get
        return sess
    monkeypatch.setattr(DL, "_bps_dl", _wrapped)
    return calls


@pytest.mark.parametrize("fm", ["quota", "down"])
def test_finmind_failure_with_empty_yahoo_not_cached_then_recovers(chips_env, monkeypatch, fm):
    loader = _arm(chips_env, monkeypatch, fm)
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA   # 回傳值與修前相同
    # 上游恢復（Yahoo 有資料）＋ 冷卻期過 → 必須拿到成功，而不是被快取住的「查無資料」
    monkeypatch.setattr(DL, "_yf_dl", Q._yf_price_frame)
    monkeypatch.setattr(DL._combined_inst_fail_cooldown, "seconds", 0)
    df, err, _ = loader.get_combined_data("2330", 180, True)
    assert err is None and df is not None and len(df) > 0


def test_finmind_failure_backs_off_within_cooldown(chips_env, monkeypatch):
    loader = _arm(chips_env, monkeypatch, "quota")
    calls = _count_upstream(monkeypatch)
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA
    n1 = calls["n"]
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA
    assert n1 >= 1 and calls["n"] == n1, "冷卻期內同一鍵不重抓（退避），且回同一份結果"


def test_genuine_empty_200_still_cached(chips_env, monkeypatch):
    loader = _arm(chips_env, monkeypatch, "none")                 # 200＋空 list、Yahoo 空
    calls = _count_upstream(monkeypatch)
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA
    n1 = calls["n"]
    monkeypatch.setattr(DL._combined_inst_fail_cooldown, "seconds", 0)
    assert tuple(loader.get_combined_data("2330", 180, True)) == _NO_DATA
    assert n1 >= 1 and calls["n"] == n1, "真空表照舊快取：第二次不再打上游"


def test_strict_flag_and_text_unchanged(chips_env, monkeypatch):
    loader = _arm(chips_env, monkeypatch, "quota")
    # strict 不因本修改而拋：確定性「查無資料」的分流與修前相同
    assert tuple(loader.get_combined_data("2330", 180, True, strict=True)) == _NO_DATA
