"""src/data/macro/cache_staleness_verdict.py — `compute_cache_staleness` 的「無法判定」加註層（共同口徑 e／g）。

出處：GPT 2026-12-11 雙案資料發布時效共同口徑（#1199 c7581270667）；稽核 c7612176310；AI2 派工第一批。
**不改** `macro_cache_reader.compute_cache_staleness`（預設行為與回傳 byte-equal；亦不動其還原鏈黃金測試）。
本函式呼叫它，再**額外**加兩個 key：

- `verdict`：`"fresh"`／`"stale"`／`"undetermined"`。「判不出來」（dataset 未登記、缺 date 欄／日期無法解析、資料日晚於 today、
  月頻 indicator 判不出）＝`"undetermined"`，⛔ 不再與「真的過期」混為 `"stale"`；其餘依 `is_stale`。
  `is_stale` 本身**不變**（仍 True，§1 不假設新鮮）。
- `dimensions`：`FreshnessDimensions`，只填「資料日距今（曆日）」；其餘五量需來源參數 → None。
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

from shared.release_contract import FreshnessDimensions
from src.data.macro.macro_cache_reader import (
    CACHE_DATASET_CADENCE,
    DEFAULT_PARQUET_CACHE_DIR,
    compute_cache_staleness,
)

VERDICT_FRESH = "fresh"
VERDICT_STALE = "stale"
VERDICT_UNDETERMINED = "undetermined"


def compute_cache_staleness_with_verdict(
    dataset: str,
    *,
    cache_dir: Path = DEFAULT_PARQUET_CACHE_DIR,
    df=None,
    today=None,
) -> dict:
    """`compute_cache_staleness` 原回傳＋`verdict`＋`dimensions`。"""
    out = compute_cache_staleness(dataset, cache_dir=cache_dir, df=df, today=today)
    _today = today or _dt.date.today()          # 與底層相同的基準日（呼叫端應傳台北日）
    _as_of = out.get("as_of")
    _cad = CACHE_DATASET_CADENCE.get(dataset)
    _undet = (
        _cad is None
        or _as_of is None
        or _as_of > _today
        or (_cad[0] == "monthly" and out.get("periods_behind") is None)
    )
    out["verdict"] = VERDICT_UNDETERMINED if _undet else (VERDICT_STALE if out["is_stale"] else VERDICT_FRESH)
    ok_age = _as_of is not None and _as_of <= _today
    out["dimensions"] = FreshnessDimensions(out["age_days"] if ok_age else None, None, None, None, None, None)
    return out
