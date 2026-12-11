"""src/compute/screener/snapshot_release_disclosure.py — 財報快照「發布期落差」揭露欄(L2 純函式)。

P1 audit G-B1 / G-A(AI2 裁示:只揭露、不阻擋、不改篩選):
  快照 loader 不核「預期最新季」,故 latest.json 落後時畫面不會自知。本函式由 meta＋當季 df 算出
  **揭露欄**,供 consumer 顯示;不影響任何篩選結果、不阻擋。

欄位(內部代碼,**不含客戶可見文案**;文字另走 Copy Gate):
  snapshot_quarter        快照最新季 `115Q2`(meta roc_year/season)
  expected_quarter        專案自訂法定截止日曆下「今天應已公布」的最新季(`shared.staleness.latest_published_quarter`)
  lag_periods             expected − snapshot 的季數差(≥1 = 落後;≤0 = 當期;無法判定 → None)
  release_state           恆為 `ReleaseState.UNDETERMINED` 的字串值:法定公告截止日 repo 內無法規原文(NV),
                          正式發布判定須待已核規則;`lag_periods` 僅為專案自訂日曆下的**參考**
  oldest_input_quarter_end  當季 df 內最舊一列的季末日(roc_year/season 最小者);缺欄 → None
  oldest_fetched_at       當季 df 內最舊 `fetched_at`(時間解析後取最小，UTC isoformat);缺欄 → None
  basis                   `ytd_basis` 的整體標註:全列 ytd_cumulative → 該值;有任一 unverified → `unverified`
M2:不得把「UNDETERMINED」改寫成新鮮/過期;零 I/O、不 log。
"""
from __future__ import annotations

import datetime as _dt
from typing import Any, Mapping

import pandas as pd

from shared.release_contract import ReleaseState
from shared.staleness import latest_published_quarter
from src.compute.screener.ytd_basis import BASIS_UNVERIFIED, BASIS_YTD, ytd_basis

_SEASON_END = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}


def _quarter_index(roc_year: int, season: int) -> int:
    return roc_year * 4 + (season - 1)


def snapshot_release_disclosure(
    meta: Mapping[str, Any] | None,
    current: pd.DataFrame | None = None,
    *,
    today: _dt.date,
) -> dict[str, Any]:
    """meta(latest.json 內容)＋當季 df → 揭露欄 dict。meta 缺／季別非法 → 各欄 None(不猜)。"""
    if not isinstance(today, _dt.date) or isinstance(today, _dt.datetime):
        raise TypeError(f"today 必須是 datetime.date：{type(today).__name__}")
    out: dict[str, Any] = {
        "snapshot_quarter": None, "expected_quarter": None, "lag_periods": None,
        "release_state": ReleaseState.UNDETERMINED.value,
        "oldest_input_quarter_end": None, "oldest_fetched_at": None, "basis": BASIS_UNVERIFIED,
    }
    exp_y, exp_s = latest_published_quarter(today)
    out["expected_quarter"] = f"{exp_y}Q{exp_s}"
    try:
        y, s = int((meta or {})["roc_year"]), int((meta or {})["season"])
        if s not in _SEASON_END:
            raise ValueError
    except (KeyError, TypeError, ValueError):
        y = s = None
    if y is not None:
        out["snapshot_quarter"] = f"{y}Q{s}"
        out["lag_periods"] = _quarter_index(exp_y, exp_s) - _quarter_index(y, s)

    if current is not None and not current.empty:
        if {"roc_year", "season"} <= set(current.columns):
            ys = pd.to_numeric(current["roc_year"], errors="coerce")
            ss = pd.to_numeric(current["season"], errors="coerce")
            idx = (ys * 4 + (ss - 1)).where(ss.isin(list(_SEASON_END)))
            if idx.notna().any():
                m = int(idx.min())
                oy, osn = m // 4, m % 4 + 1
                mo, dd = _SEASON_END[osn]
                out["oldest_input_quarter_end"] = _dt.date(oy + 1911, mo, dd)
        if "fetched_at" in current.columns:
            # 以時間解析取最小（不靠字串序；格式混雜時無法解析者略過，全無法解析 → None）
            _t = pd.to_datetime(current["fetched_at"], utc=True, errors="coerce").dropna()
            if not _t.empty:
                out["oldest_fetched_at"] = _t.min().isoformat()
        b = ytd_basis(current)
        out["basis"] = BASIS_YTD if (b == BASIS_YTD).all() else BASIS_UNVERIFIED
    return out
