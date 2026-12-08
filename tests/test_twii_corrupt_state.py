"""tests/test_twii_corrupt_state.py — W-TWII-CORRUPT-A（DG-TWII-CORRUPT-STATE 方案 A；客戶裁示 #1199 c7527759854）。

範圍只限 TWII 卡與日 K：
  * 壞檔／截斷／無法解讀／必要欄位缺失／結構（轉型）錯誤 → **紅**（既有固定文案「台股加權指數暫時無法讀取」，不補 0、無收盤值）
  * 缺檔／合法空表 → **灰**「資料未取得」（維持現況）
  * L1 簽名與舊欄位不變；`load_parquet_safe` 本體與其他呼叫點行為不變；讀成功時 `.attrs` 不多任何欄位。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.macro import macro_cache_reader as R

_GOOD = pd.DataFrame({
    "date": pd.to_datetime(["2026-12-03", "2026-12-04", "2026-12-05"]),
    "open": [1.0, 2.0, 3.0], "high": [2.0, 3.0, 4.0], "low": [1.0, 1.0, 2.0], "close": [1.5, 2.5, 3.5],
    "volume": [1, 2, 3], "fetched_at": ["2026-12-05T10:00:00Z"] * 3,
})
_RED = ("truncated", "random_bytes", "missing_close_col", "close_not_numeric", "empty_no_required_cols")          # 卡與日 K 都紅
_RED_KBAR_ONLY = ("missing_ohlc_col", "open_not_numeric")      # close 讀得到（卡正常）、日 K 欄位缺／轉型錯 → 只日 K 紅
_GRAY = ("missing_file", "empty_table")


def _write(case: str, p) -> None:
    p.unlink(missing_ok=True)
    if case == "missing_file":
        return
    if case == "truncated":
        _GOOD.to_parquet(p)
        b = p.read_bytes()
        p.write_bytes(b[: len(b) // 2])
    elif case == "random_bytes":
        p.write_bytes(np.random.default_rng(0).bytes(500))
    elif case == "missing_close_col":
        _GOOD.drop(columns=["close"]).to_parquet(p)
    elif case == "missing_ohlc_col":
        _GOOD.drop(columns=["high"]).to_parquet(p)
    elif case == "close_not_numeric":
        _GOOD.assign(close=["a", "b", "c"]).to_parquet(p)
    elif case == "open_not_numeric":
        _GOOD.assign(open=["a", "b", "c"]).to_parquet(p)
    elif case == "empty_no_required_cols":          # 0 列且缺必要欄位（只有 date）＝ schema 不符，不是合法空表 → 紅
        _GOOD[["date"]].iloc[0:0].to_parquet(p)
    elif case == "all_nan_close":                    # close 全 NaN：裁示未涵蓋（待 GPT 裁定），現況維持灰
        _GOOD.assign(close=np.nan).to_parquet(p)
    elif case == "empty_table":
        _GOOD.iloc[0:0].to_parquet(p)
    elif case == "valid":
        _GOOD.to_parquet(p)
    else:  # pragma: no cover
        raise AssertionError(case)


@pytest.fixture
def cache(tmp_path):
    return tmp_path


# ── L1：read_status 只掛在「空結果」 ───────────────────────────────
@pytest.mark.parametrize("case", _RED)
def test_l1_red_cases_carry_red_status(cache, case):
    _write(case, cache / "twii_ohlcv.parquet")
    for out in (R.load_twii_close(cache), R.load_twii_ohlc(cache)):
        assert len(out) == 0, case
        assert out.attrs.get("read_status") in R.READ_STATUS_RED, (case, dict(out.attrs))
        assert out.attrs.get("read_error"), case


@pytest.mark.parametrize("case", _RED_KBAR_ONLY)
def test_l1_kbar_only_red_cases(cache, case):
    _write(case, cache / "twii_ohlcv.parquet")
    assert len(R.load_twii_close(cache)) == 3 and "read_status" not in R.load_twii_close(cache).attrs
    o = R.load_twii_ohlc(cache)
    assert len(o) == 0 and o.attrs.get("read_status") in R.READ_STATUS_RED and o.attrs.get("read_error"), dict(o.attrs)


@pytest.mark.parametrize("case", _GRAY)
def test_l1_gray_cases_are_not_red(cache, case):
    _write(case, cache / "twii_ohlcv.parquet")
    for out in (R.load_twii_close(cache), R.load_twii_ohlc(cache)):
        assert len(out) == 0, case
        assert out.attrs.get("read_status") in (R.READ_STATUS_MISSING_FILE, R.READ_STATUS_EMPTY), case
        assert out.attrs["read_status"] not in R.READ_STATUS_RED


def test_l1_valid_file_has_no_read_status_and_same_attr_keys(cache):
    _write("valid", cache / "twii_ohlcv.parquet")
    c, o = R.load_twii_close(cache), R.load_twii_ohlc(cache)
    assert len(c) == 3 and len(o) == 3
    for out in (c, o):
        assert "read_status" not in out.attrs and "read_error" not in out.attrs
        assert {"is_stale", "stale_reason", "as_of", "age_days", "upstream_error"} <= set(out.attrs)


def test_l1_signature_and_return_types_unchanged():
    import inspect
    for fn, ret in ((R.load_twii_close, pd.Series), (R.load_twii_ohlc, pd.DataFrame)):
        sig = inspect.signature(fn)
        assert list(sig.parameters) == ["cache_dir", "today"], fn
        assert sig.parameters["today"].kind is inspect.Parameter.KEYWORD_ONLY
        assert sig.parameters["cache_dir"].default == R.DEFAULT_PARQUET_CACHE_DIR
    assert isinstance(R.load_twii_close(R.Path("/nonexistent_dir_xyz")), pd.Series)
    assert isinstance(R.load_twii_ohlc(R.Path("/nonexistent_dir_xyz")), pd.DataFrame)


# ── 其他呼叫點不變：load_parquet_safe 本體行為（None、無 attrs）與 helper 判定一致 ──
@pytest.mark.parametrize("case", _RED + _RED_KBAR_ONLY + _GRAY + ("valid",))
def test_other_callers_load_parquet_safe_unchanged(cache, case):
    p = cache / "twii_ohlcv.parquet"
    _write(case, p)
    req = {"date", "close"}
    safe = R.load_parquet_safe(p, req)
    df, status, _detail = R._read_parquet_with_status(p, req, quiet=True)
    assert (safe is None) == (df is None), case
    if case in ("close_not_numeric", "open_not_numeric", "missing_ohlc_col"):
        return          # 讀得到且 {date,close} 齊全：load_parquet_safe 回 df（轉型錯誤是 loader 內才發生）
    if safe is None:
        assert status != "", case
        assert not hasattr(safe, "attrs")      # None：沒有任何旁路欄位
    else:
        assert "read_status" not in safe.attrs


# ── L3＋UI2：端到端狀態（紅 / 灰），不補 0 ──────────────────────────
@pytest.fixture
def ui2(cache, monkeypatch):
    oc, oo = R.load_twii_close, R.load_twii_ohlc
    monkeypatch.setattr(R, "load_twii_close", lambda *a, **k: oc(cache, **k))
    monkeypatch.setattr(R, "load_twii_ohlc", lambda *a, **k: oo(cache, **k))
    from src.services.ui2 import real_canonical as RC
    from src.services.ui2.real_feed import read_real_snapshot
    from src.services.ui2.vm_common import field_from_spec
    return RC, read_real_snapshot, field_from_spec


@pytest.mark.parametrize("case", _RED)
def test_ui2_red_for_card_and_kbar(cache, ui2, case):
    RC, read_snap, field_from_spec = ui2
    _write(case, cache / "twii_ohlcv.parquet")
    snap = read_snap()
    card = RC.twii_card_spec(snap)
    assert card["state"] == "unavailable" and card["reason"] == "台股加權指數暫時無法讀取", (case, card)
    kb = RC.kbar_chart_spec(snap)
    assert kb["field"]["state"] == "unavailable" and kb["candles"] == [], (case, kb)
    assert kb["field"]["reason"] == "台股日 K 暫時無法讀取" or "暫時無法讀取" in kb["field"]["reason"], kb["field"]
    assert str(field_from_spec(card).state).endswith("UNAVAILABLE")


@pytest.mark.parametrize("case", _GRAY)
def test_ui2_gray_for_card_and_kbar(cache, ui2, case):
    RC, read_snap, field_from_spec = ui2
    _write(case, cache / "twii_ohlcv.parquet")
    snap = read_snap()
    card = RC.twii_card_spec(snap)
    assert card.get("state") is None and card["missing_kind"] == "not_fetched", (case, card)
    kb = RC.kbar_chart_spec(snap)
    assert kb["field"].get("missing_kind") == "not_fetched" and kb["field"].get("state") is None, (case, kb)
    assert str(field_from_spec(card).state).endswith("MISSING")


def test_ui2_valid_file_not_red(cache, ui2):
    RC, read_snap, _f = ui2
    _write("valid", cache / "twii_ohlcv.parquet")
    snap = read_snap()
    assert snap.twii_error == "" or snap.twii is not None
    card = RC.twii_card_spec(snap)
    assert card.get("state") != "unavailable" and card.get("missing_kind") is None, card


def test_l3_failed_flag_matrix(cache, monkeypatch):
    from src.services import market_twii_view_service as M
    oc, oo = R.load_twii_close, R.load_twii_ohlc
    monkeypatch.setattr(R, "load_twii_close", lambda *a, **k: oc(cache, **k))
    monkeypatch.setattr(R, "load_twii_ohlc", lambda *a, **k: oo(cache, **k))
    for case in _RED + _GRAY:
        _write(case, cache / "twii_ohlcv.parquet")
        for with_ohlc in (False, True):
            v = M.get_twii_trend_view(5, with_ohlc=with_ohlc)
            assert v.ok is False and len(v.close) == 0, (case, with_ohlc)       # 不補 0、不留收盤值
            assert v.failed is (case in _RED), (case, with_ohlc, v.error)
            if case in _RED:
                assert v.error.startswith("ParquetCorrupt:"), v.error
    for case in _RED_KBAR_ONLY:
        _write(case, cache / "twii_ohlcv.parquet")
        card = M.get_twii_trend_view(5, with_ohlc=False)
        assert card.ok is True and card.failed is False, case                    # 卡片路徑只讀 close：不受影響
        kb = M.get_twii_trend_view(5, with_ohlc=True)
        assert kb.ok is False and kb.failed is True and len(kb.close) == 0, case


@pytest.mark.parametrize("case", _RED_KBAR_ONLY)
def test_kbar_only_red_keeps_card_normal_and_kbar_red(cache, ui2, case):
    RC, read_snap, _f = ui2
    _write(case, cache / "twii_ohlcv.parquet")
    snap = read_snap()
    card = RC.twii_card_spec(snap)
    assert card.get("state") != "unavailable" and card.get("missing_kind") is None, (case, card)   # 卡不受影響
    kb = RC.kbar_chart_spec(snap)
    assert kb["field"]["state"] == "unavailable" and kb["candles"] == [], (case, kb)


def test_empty_table_with_required_columns_is_gray_but_without_them_is_red(cache):
    """MUST-1（O1 QA c7530201352）：合法空表（0 列、欄位齊全）灰；0 列且缺必要欄位紅 —— 判定順序釘死。"""
    p = cache / "twii_ohlcv.parquet"
    _write("empty_table", p)
    assert R.load_twii_close(cache).attrs["read_status"] == R.READ_STATUS_EMPTY
    assert R.load_twii_ohlc(cache).attrs["read_status"] == R.READ_STATUS_EMPTY
    _write("empty_no_required_cols", p)
    assert R.load_twii_close(cache).attrs["read_status"] == R.READ_STATUS_MISSING_COLUMNS
    assert R.load_twii_ohlc(cache).attrs["read_status"] == R.READ_STATUS_MISSING_COLUMNS


def test_all_nan_close_is_unclassified_and_stays_gray_as_before(cache, monkeypatch):
    """SHOULD-1（O1 QA c7530201352）：close 全 NaN 的歸類**未經裁示**（待 GPT 裁定；BACKLOG NUI2-TWII-CORRUPT-AS-MISSING 已登記）。
    現況＝回空且無 read_status → L3 灰；這是**修改前就有的行為（非本 PR 退步）**。本測試只釘現況，不代表已核准歸類；
    日後裁示後須同步改本測試與 L1 註解。"""
    from src.services import market_twii_view_service as M
    p = cache / "twii_ohlcv.parquet"
    _write("all_nan_close", p)
    out = R.load_twii_close(cache)
    assert len(out) == 0 and "read_status" not in out.attrs
    monkeypatch.setattr(R, "load_twii_close", lambda *a, **k: out)      # L3 吃到的就是這份「全 NaN → 空、無 read_status」
    v = M.get_twii_trend_view(5)
    assert v.ok is False and v.failed is False
