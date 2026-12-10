"""shared/vix_canonical.py — VIX 單一正規化介面（Q6 Phase 0；L0 純函式，尚無任何 consumer）。

為何存在：VIX 有 S（macro_snapshot）／F（dividend_station）／R（risk_radar）三條取數路徑，
壞值、在途棒、精度處理各自不同。本模組只定義「一組收盤棒 → 一個有狀態的觀測值」的單一規則，
Phase 1+ 才由各路徑逐一委派；本批**不接任何 consumer**。

規則（Fail Loud, Never Fake；Missing ≠ 0）：
  1. 空序列／無任何棒 → MISSING（value=None），不補 0、不補舊值。
  2. 末棒日期＝今日（美東）且現在 < 16:15 ET ＋ 30 分緩衝 → 視為「在途棒」丟棄，改取前一棒，
     狀態 INPROGRESS_DROPPED；無前一棒 → MISSING。
  3. 取用棒的值：非實數／NaN／±inf → INVALID_NONFINITE；≤0 或 > VIX_FETCH_MAX(100) → INVALID_RANGE
     （皆 value=None；不回退到更舊的有效棒——壞值不被舊值掩蓋）。
  4. PIT：棒日期 > 現在美東日 → INVALID_FUTURE（fail closed，value=None，不回退舊棒、不當最新值）。
  5. 同日重複棒：值相同 → 去重；值不同 → INVALID_DUPLICATE（value=None，不依輸入順序猜）。
  6. 內部全精度，不四捨五入；僅 `display_1dp()` 供顯示層使用。

⚠ 候選、待發布實證：INPROGRESS_BUFFER_MIN=30 與 16:15 ET 收盤棒定稿時點為候選常數，
   尚未取得上游發布時點實證；不主張任何 Yahoo 資料權利。不內建美股休市日曆（不捏造）。

⛔ 本檔不 import streamlit／任何 L1+（L0）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Iterable, Optional, Tuple

from shared.vix_validity import VIX_FETCH_MAX, vix_value_or_none

STATUS_OK = "OK"
STATUS_MISSING = "MISSING"
STATUS_INVALID_RANGE = "INVALID_RANGE"
STATUS_INVALID_NONFINITE = "INVALID_NONFINITE"
STATUS_INPROGRESS_DROPPED = "INPROGRESS_DROPPED"
STATUS_INVALID_FUTURE = "INVALID_FUTURE"        # 棒日期 > 現在美東日（前視風險，40·§4.5）
STATUS_INVALID_DUPLICATE = "INVALID_DUPLICATE"  # 同日多筆且值不同（不採用、不猜）

#: 美東收盤棒（CBOE VIX 16:15 ET 結算）。候選、待發布實證。
CLOSE_ET = time(16, 15)
#: 候選、待發布實證：收盤後緩衝分鐘數，期間內當日棒視為在途。
INPROGRESS_BUFFER_MIN = 30


#: 在途棒策略：'drop'（預設，Phase 0 契約）丟棄當日在途棒；'keep' 不丟（供「保持現行比較結果不變」的 consumer，
#: 如 F 路徑 Phase 1；盤中未定稿值仍被採用＝DH-INTRADAY 的 VIX 部分尚未解決，待發布時點實證＋金融 Gate 另案切 drop）。其他值 ValueError。
INPROGRESS_POLICIES = ("drop", "keep")


@dataclass(frozen=True)
class VixObservation:
    value: Optional[float]
    as_of: Optional[date]
    status: str
    source: Optional[str] = None
    fetched_at: Optional[datetime] = None


def _et_now(now_utc: datetime) -> datetime:
    from zoneinfo import ZoneInfo
    if now_utc.tzinfo is None:
        raise ValueError("now_utc must be timezone-aware")
    return now_utc.astimezone(ZoneInfo("America/New_York"))


def _is_inprogress(bar_date: date, now_utc: datetime) -> bool:
    et = _et_now(now_utc)
    if bar_date != et.date():
        return False
    cutoff = datetime.combine(et.date(), CLOSE_ET, tzinfo=et.tzinfo) + timedelta(minutes=INPROGRESS_BUFFER_MIN)
    return et < cutoff


def _classify(raw) -> Tuple[Optional[float], Optional[str]]:
    """(value, None) 有效；(None, 狀態) 無效。"""
    v = vix_value_or_none(raw, upper=VIX_FETCH_MAX)
    if v is not None:
        return v, None
    try:
        finite = isinstance(raw, (int, float)) and not isinstance(raw, bool) and math.isfinite(raw)
    except (TypeError, ValueError, OverflowError):
        finite = False
    if not finite:
        try:
            import numpy as np  # 與 vix_validity 同依賴
            finite = isinstance(raw, np.floating) and bool(np.isfinite(raw)) or (
                isinstance(raw, np.integer))
        except Exception:
            finite = False
    return None, (STATUS_INVALID_RANGE if finite else STATUS_INVALID_NONFINITE)


def _is_scalar_number_or_none(v) -> bool:
    import numbers
    return v is None or isinstance(v, (numbers.Number, bool))


def _is_nan(v) -> bool:
    try:
        return v is not None and not isinstance(v, (bool, complex)) and bool(v != v)
    except Exception:
        return False


def canonicalize_vix(
    bars: Iterable[Tuple[date, object]],
    now_utc: datetime,
    *,
    source: Optional[str] = None,
    fetched_at: Optional[datetime] = None,
    inprogress_policy: str = "drop",
) -> VixObservation:
    """bars＝(交易日 date, 收盤值) 序列（任意順序，依日期排序後取末日；規則見模組 docstring）。"""
    if inprogress_policy not in INPROGRESS_POLICIES:
        raise ValueError(f"inprogress_policy must be one of {INPROGRESS_POLICIES}, got {inprogress_policy!r}")
    seq = sorted(((d, v) for d, v in bars), key=lambda t: t[0])
    if not seq:
        return VixObservation(None, None, STATUS_MISSING, source, fetched_at)
    if seq[-1][0] > _et_now(now_utc).date():
        return VixObservation(None, seq[-1][0], STATUS_INVALID_FUTURE, source, fetched_at)
    dropped = False
    if inprogress_policy == "drop" and _is_inprogress(seq[-1][0], now_utc):
        dropped = True
        last_d = seq[-1][0]
        seq = [t for t in seq if t[0] != last_d]
        if not seq:
            return VixObservation(None, None, STATUS_MISSING, source, fetched_at)
    d = seq[-1][0]
    same = [v for dd, v in seq if dd == d]
    # 型別檢查（fail closed）：非純量（ndarray／list／Series…）不比較，避免 ValueError 外洩
    if any(not _is_scalar_number_or_none(v) for v in same):
        return VixObservation(None, d, STATUS_INVALID_NONFINITE, source, fetched_at)
    # 先剔除 NaN 再判重：NaN 重複不是「值衝突」；全為 NaN／None 則保留首筆交 _classify 判壞值
    kept = [v for v in same if not _is_nan(v)]
    if any(not (v == kept[0]) for v in kept[1:]):
        return VixObservation(None, d, STATUS_INVALID_DUPLICATE, source, fetched_at)
    raw = kept[0] if kept else same[0]
    val, bad = _classify(raw)
    if bad is not None:
        return VixObservation(None, d, bad, source, fetched_at)
    return VixObservation(val, d, STATUS_INPROGRESS_DROPPED if dropped else STATUS_OK, source, fetched_at)


def display_1dp(obs: VixObservation) -> Optional[str]:
    """顯示層專用：有值才格式化為 1 位小數；無值 → None（不顯示 0.0）。"""
    return None if obs.value is None else f"{obs.value:.1f}"
