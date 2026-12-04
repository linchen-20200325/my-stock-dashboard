"""src/services/tw_pmi_fact_service.py — 台灣 PMI 最新月「事實」的薄 L3 唯讀層（#1199 r02 R-5；UI2 資料頁 M5 第 5 項）。

單一職責：把 L1 既有讀取器 `macro_cache_reader.load_tw_pmi_history()`（git 追蹤的 `data_cache/tw_pmi.parquet`，
cron `scripts/update_macro_history.py` 由 data.gov.tw dataset 6100 寫入）的**最新一列**判成一個 frozen `TwPmiFact`
（值、資料月、來源字樣、抓取時間、新鮮度、上游狀態、原因碼）。**只回事實，不下判斷。**

為什麼存在：UI2 唯一做 I/O 的 `services/ui2/real_feed.py` 不得 import L1（G2F）；本層包一層，
**不新增** fetcher／網路取數／公式／門檻／cache。

- 新鮮度：委派 L0 `shared.staleness.monthly_release_status`（與 L1 `compute_cache_staleness` 月頻分支同一判定；
  不經 L1 該函式，因其登記表受釘檔保護，見 `_staleness_and_upstream`），
  發布延遲取既有 `MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]`；CLAUDE.md §2.3「CIER／data.gov.tw TW PMI 月後第 1 營業日」）。
  本檔**不訂任何天數**（§3.3）。
- 上游狀態：同一次判定的 `upstream_state`（L0 `shared.upstream_state` 三態；⛔ 不蘊含資料新鮮）。
- 合理範圍：既有 SSOT `shared.signal_thresholds.PMI_VALID_MIN／MAX`（[30, 70]）。
- 基準日：台北今日（只取一次；測試可注入 `today`）。

判定順序（先到先贏；reason → (ok, failed) 見各分支）：
  1 L1 呼叫丟例外                         → failed      `read_exception`
  2 L1 回 None：檔不存在                  → 缺          `source_absent_or_unreadable`
  2b L1 回 None：檔存在但讀不出（壞檔／空檔／缺欄）→ failed `source_unreadable`（🔴，非「資料未備」）
  3 `date` 欄沒有任何可解析日期           → 缺          `no_valid_date`
  4 最新資料月有多列                       → 資料異常    `duplicate_latest_month`（⛔ 自選一列；fail closed）
  5 最新資料月晚於台北今日                 → 資料異常    `future_as_of`（⛔ 給值）
  5b 最新列 source ≠ `EXPECTED_TW_PMI_SOURCE`    → 資料異常    `source_mismatch`（⛔ 給值；fail closed）
  6 最新列 pmi 非有限數                    → 缺          `value_not_finite`（⛔ 退回更早一列冒充最新）
  7 最新列 pmi 不在 [30, 70]               → 資料異常    `value_out_of_range`
  8 新鮮度判定本身丟例外                   → 可用但新鮮度未判定（`is_stale=None`；⛔ 當新鮮）
  9 其餘                                   → 可用（`is_stale` 照 L1 判定）

⛔ 本檔刻意不做：顯名／出處文案（已核准字樣在 L0 `shared/ui2_contract/tw_pmi_credit.py`，由 L3 `real_canonical` 附加；本檔不碰）、PMI 值上畫面、紅黃綠燈、任何判讀。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

#: L1 `CACHE_DATASET_CADENCE` 的 dataset key（＝parquet 檔名去副檔名）。
TW_PMI_DATASET: str = "tw_pmi"

#: 發布延遲登記 key（`shared.staleness.MACRO_PUBLICATION_LAG_DAYS`；台灣 PMI 沿用 session key `ism_pmi`）。
PMI_LAG_INDICATOR: str = "ism_pmi"

#: cron `scripts/update_macro_history.py` 寫入 `tw_pmi.parquet` 的 `source` 字樣（由測試與該 script 該行逐字比對）。
#: 最新列 source 不等於它 ⇒ 不是本 cron 寫的資料，⛔ 當 PMI 給值（fail closed）。
EXPECTED_TW_PMI_SOURCE: str = "data.gov.tw:dataset:6100"

# ── reason 碼（內部碼；ok 為 ""）─────────────────────────────────────────────
REASON_OK: str = ""
REASON_READ_EXCEPTION: str = "read_exception"
REASON_SOURCE_ABSENT: str = "source_absent_or_unreadable"
REASON_SOURCE_UNREADABLE: str = "source_unreadable"        # 檔存在但讀不出（壞檔／空檔／缺欄）→ 🔴，非「資料未備」
REASON_SOURCE_MISMATCH: str = "source_mismatch"            # 最新列 source 字樣不是 cron 寫入的那個 → 🔴 資料異常
REASON_NO_VALID_DATE: str = "no_valid_date"
REASON_DUPLICATE_LATEST_MONTH: str = "duplicate_latest_month"
REASON_FUTURE_AS_OF: str = "future_as_of"
REASON_VALUE_NOT_FINITE: str = "value_not_finite"
REASON_VALUE_OUT_OF_RANGE: str = "value_out_of_range"

#: 「資料本身異常」的原因碼（⇒ 畫面紅色不可用／異常；其餘不可用原因＝缺）。
ANOMALY_REASONS: frozenset = frozenset({REASON_DUPLICATE_LATEST_MONTH, REASON_FUTURE_AS_OF, REASON_VALUE_OUT_OF_RANGE,
                                        REASON_SOURCE_MISMATCH})


@dataclass(frozen=True)
class TwPmiFact:
    """台灣 PMI 最新資料月的事實（原樣；⛔ 判讀）。

    - `ok=True` ⇔ `value` 為 [30, 70] 內有限數、`as_of` 為 ISO 資料月月初（`YYYY-MM-01`）。
    - `failed=True` ⇔ 讀取例外（`reason=read_exception`）。
    - `anomaly=True` ⇔ 資料自相矛盾／超出合理範圍／未來日（`reason ∈ ANOMALY_REASONS`）。
    - `is_stale`：True／False＝L1 判定；None＝判定本身失敗（⛔ 當新鮮）。`ok=False` 時恆 None。
    - `source`／`fetched_at`：最新列原樣字樣（列級來源字樣；缺 → ""）。
      ⛔ 本層不做來源分級（official／secondary 等屬引擎輸入契約，只准 L0／L2／risk_cap_apply 讀；見 C2a 讀者守衛）。
    """

    ok: bool
    value: float | None
    as_of: str | None
    source: str
    fetched_at: str
    is_stale: bool | None
    upstream_state: str
    reason: str
    failed: bool = False
    anomaly: bool = False


def _taipei_today():
    """台北今日（台灣無 DST）。"""
    from datetime import datetime

    from shared.twii_ohlc_contract import taipei_tz
    return datetime.now(taipei_tz()).date()


def _not_ok(reason: str, *, as_of: str | None = None, failed: bool = False) -> TwPmiFact:
    return TwPmiFact(ok=False, value=None, as_of=as_of, source="", fetched_at="", is_stale=None,
                     upstream_state="", reason=reason, failed=failed, anomaly=reason in ANOMALY_REASONS)


def _cell_text(row, col: str) -> str:
    """欄位文字（去前後空白；缺欄／非字串 → ""）。⛔ 不用於 `source` 的比對（見 `get_tw_pmi_fact` 的 Y1：必須逐字相等）。"""
    if col not in row.index:
        return ""
    v = row[col]
    return v.strip() if isinstance(v, str) else ""


def _staleness_and_upstream(_mcr, cache_dir, as_of, today) -> tuple[bool, str, str]:
    """月頻新鮮度＋上游抓取狀態（皆委派 L0 既有 SSOT；⛔ 本檔不訂天數、不新增門檻）。

    為什麼不呼叫 L1 `compute_cache_staleness("tw_pmi")`：該函式只認 `CACHE_DATASET_CADENCE` 登記的 dataset，
    而 `macro_cache_reader.py` 受 revert-chain 釘檔保護（不得為本功能動它）→ 未登記一律判「過期」（非真的過舊）。
    故此處直接用同一組 L0 判定（`shared.staleness.monthly_release_status`、`shared.upstream_state`）；
    規則與 L1 月頻分支一致：落後 ≥1 個發布期、或判不出來 ⇒ 過期（§1 不假設新鮮）。
    發布延遲取既有 `MACRO_PUBLICATION_LAG_DAYS["ism_pmi"]`（台灣 PMI；CLAUDE.md §2.3）。
    """
    from shared.fetch_outcome import META_EVIDENCE_KEY, META_OUTCOME_KEY
    from shared.staleness import monthly_release_status
    from shared.upstream_state import classify_upstream, upstream_state_value

    behind, _overdue = monthly_release_status(as_of, indicator=PMI_LAG_INDICATOR, today=today)
    is_stale = True if (behind is None or behind >= 1) else False
    entry = (_mcr.read_cache_metadata(cache_dir).get("datasets") or {}).get(TW_PMI_DATASET) or {}
    state, ev = classify_upstream(entry.get("last_error"), entry.get(META_OUTCOME_KEY), entry.get(META_EVIDENCE_KEY))
    return is_stale, upstream_state_value(state), ev


def get_tw_pmi_fact(*, today=None, cache_dir=None) -> TwPmiFact:
    """讀本地 PMI 歷史 → 最新資料月事實（唯讀、⛔ 網路、⛔ 快取、⛔ 寫檔）。

    Args:
        today: 基準日（`datetime.date`；測試注入）。None → 只取一次台北今日。
        cache_dir: cache 目錄（測試注入）。None → L1 預設 `data_cache/`。
    """
    import pandas as pd

    from shared.signal_thresholds import PMI_VALID_MAX, PMI_VALID_MIN
    from src.data.macro import macro_cache_reader as _mcr

    _dir = _mcr.DEFAULT_PARQUET_CACHE_DIR if cache_dir is None else cache_dir
    _today = today if today is not None else _taipei_today()

    try:
        df = _mcr.load_tw_pmi_history(_dir)
    except Exception as e:  # noqa: BLE001 — 讀不到就講出來（§1）：log 全文、事實只留原因碼
        print(f"[tw_pmi_fact_service] 讀取 PMI 歷史失敗：{e!r}")
        return _not_ok(REASON_READ_EXCEPTION, failed=True)
    if df is None:
        if (_dir / _mcr.TW_PMI_PARQUET_NAME).exists():  # 檔在但讀不出（壞檔／空檔／缺欄）≠ 資料未備 → 🔴
            print(f"[tw_pmi_fact_service] {_mcr.TW_PMI_PARQUET_NAME} 存在但無法讀取（壞檔／空檔／缺欄）→ 失敗")
            return _not_ok(REASON_SOURCE_UNREADABLE, failed=True)
        return _not_ok(REASON_SOURCE_ABSENT)           # 缺檔：L1 已 print 原因

    dates = pd.to_datetime(df["date"], errors="coerce")
    n_bad = int(dates.isna().sum())
    if n_bad:
        print(f"[tw_pmi_fact_service] {n_bad} 列 date 無法解析（不補值；只用可解析列找最新月）")
    if dates.notna().sum() == 0:
        return _not_ok(REASON_NO_VALID_DATE)
    latest = dates.max()
    as_of = latest.date().isoformat()
    rows = df[dates == latest]
    if len(rows) != 1:
        print(f"[tw_pmi_fact_service] 最新資料月 {as_of} 有 {len(rows)} 列，無法判定哪列為真 → 不給值")
        return _not_ok(REASON_DUPLICATE_LATEST_MONTH)
    if latest.date() > _today:
        print(f"[tw_pmi_fact_service] 最新資料月 {as_of} 晚於台北今日 {_today}（時鐘或上游日期異常）→ 不給值")
        return _not_ok(REASON_FUTURE_AS_OF)
    row = rows.iloc[0]
    # Y1：來源必須與預期字樣**逐字相等**（⛔ 去空白後才比：前後有空白的 source 不是 cron 寫的字樣 → source_mismatch）。
    source = row["source"] if "source" in row.index else None
    if not (isinstance(source, str) and source == EXPECTED_TW_PMI_SOURCE):
        print(f"[tw_pmi_fact_service] 最新資料月 {as_of} 的 source={row.get('source')!r} "
              f"≠ 預期 {EXPECTED_TW_PMI_SOURCE!r} → 不給值")
        return _not_ok(REASON_SOURCE_MISMATCH, as_of=as_of)
    v = pd.to_numeric(pd.Series([row["pmi"]]), errors="coerce").iloc[0]
    if not (isinstance(v, (int, float)) and math.isfinite(float(v))):
        print(f"[tw_pmi_fact_service] 最新資料月 {as_of} 的 pmi 非有限數 {row['pmi']!r} → 不給值（⛔ 退回更早一列）")
        return _not_ok(REASON_VALUE_NOT_FINITE, as_of=as_of)
    v = float(v)
    if not (PMI_VALID_MIN <= v <= PMI_VALID_MAX):
        print(f"[tw_pmi_fact_service] 最新資料月 {as_of} 的 pmi={v} 超出合理範圍 "
              f"[{PMI_VALID_MIN}, {PMI_VALID_MAX}] → 不給值")
        return _not_ok(REASON_VALUE_OUT_OF_RANGE, as_of=as_of)

    try:
        is_stale, upstream, _ev = _staleness_and_upstream(_mcr, _dir, latest.date(), _today)
        if upstream:
            print(f"[tw_pmi_fact_service] 上游最近一次抓取狀態（只進 log）：{upstream} {_ev}")
    except Exception as e:  # noqa: BLE001 — 判定失敗 ≠ 新鮮（is_stale=None）；log 全文
        print(f"[tw_pmi_fact_service] 新鮮度判定失敗，視為未判定：{e!r}")
        is_stale, upstream = None, ""
    return TwPmiFact(ok=True, value=v, as_of=as_of, source=source, fetched_at=_cell_text(row, "fetched_at"),
                     is_stale=is_stale,
                     upstream_state=upstream, reason=REASON_OK)


# ── 顯名：已核准字樣落在 L0 `shared/ui2_contract/tw_pmi_credit.py::TW_PMI_SOURCE_CREDIT`（本檔不重寫、不 import；L3 `real_canonical` 附加）。
