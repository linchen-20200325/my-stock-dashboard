"""Real-data Preview 的 feed：**New UI2 唯一做 I/O 的檔**（NUI2-REAL-FEED A2；G2F 守衛）。

    Existing Canonical Services → **本檔（UI2 Feed Adapter）** → `real_canonical`（純函式）→ 既有 VM builder → UI2

只呼叫三個 L3 canonical service（**唯讀、無 session 寫入、無網路**；前兩個實查見
`docs/vnext/NEWUI2_REAL_FEED_MAPPING_2026-11-03.md` §2）：
1. `market_twii_view_service.get_twii_trend_view(1)`：讀 git 追蹤的 `data_cache/twii_ohlcv.parquet`（不快取、不碰 session）。
   Issue #1099 PR-2：同一個函式再呼叫一次 `get_twii_trend_view(TWII_KBAR_DAYS, with_ohlc=True)` 供 📊 主圖日 K
   （白名單名稱不變；卡片那次 `TWII_CARD_DAYS=1` 不變；兩次結果的同源對帳在 `real_canonical`）。
2. `allocation_service.get_macro_regime(strict=True, require_valid_risk_cap=True)`：全站唯一的位階橋樑
   （只 `session_state.get('warroom_summary')` ＋ 讀本地 `macro_state.json`／`risk_cap_state.json`）；
   **strict**：讀壞了 ≠ 未評估（非 strict 會把例外吞成未評估）。`require_valid_risk_cap=True` 與 Legacy New UI
   市場頁同一呼叫；回傳的 Risk Cap 欄位**不收**（UI2 Risk Cap 恆 `⬜ 無法判定`）。
3. `tw_pmi_fact_service.get_tw_pmi_fact()`（#1199 r02 R-5）：讀 git 追蹤的 `data_cache/tw_pmi.parquet`（L1 既有
   `load_tw_pmi_history`；data.gov.tw dataset 6100）＋同目錄 `metadata.json`（新鮮度／上游三態）；不快取、不碰 session。

本檔**不**：轉語意（交給 `real_canonical`）、快取、寫 session／檔案、連網、呼叫任何 producer／寫入函式
（`refresh_macro_now`、`get_allocation`〔寫 `_alloc_*` session〕、`register_*`、`apply_*`、
`compute_and_lock_risk_cap`、`risk_cap_history_*`、`get_account`、`build_login_url`〔寫 `_oauth_state`＋nonce〕、
`get_holdings`、任何 save／write／delete／bind）。⛔ import streamlit、`src.data`、`src.compute`（G2F 鎖定）。

每次 rerun 由殼呼叫**一次** `read_real_snapshot()`，四頁共用同一份（位階三處同一次呼叫結果）。
期間切換（2026-11-26；#1199 留言 7186846291／7186895108 客戶 R16 具名授權）：`read_real_snapshot(days=)`／`_read_twii_kbar(days)` 讀「所選期間」
（只 20／60 日〔R20 #1199 7191058929 取代前版：120 另案〕；預設 20＝無參呼叫與切換功能之前逐值相同；卡片那次仍恆 `TWII_CARD_DAYS=1`；仍是白名單內同一個
`get_twii_trend_view` 與 `twii_kbar_fact_of`，**不新增名稱**）。非法值 → `ValueError`，且在**任何**快取讀取之前（fail closed）。
例外與 canonical 契約違反一律在讀取期接住 → 該事實只記錯誤代碼（例外型別名，僅存 snapshot 內部欄位；訊息全文只 print 進 log；P1 QA 起畫面一律不放型別名）→
由 `real_canonical` 映射成紅色 Unavailable；各事實互相隔離（一個壞不拖垮另一個；日 K 與卡片亦然）。
"""
from __future__ import annotations

from src.services.ui2.real_canonical import (
    ERROR_CODE_RE, RealFeedSnapshot, RegimeFact, TwiiFact, exception_code, pmi_fact_of, twii_kbar_fact_of,
    validate_regime_fact, validate_twii_fact,
)

#: 卡片只顯示最新一筆收盤（取尾端 1 個交易日；「畫幾天」屬呈現決策，卡片＝1）。
TWII_CARD_DAYS = 1
#: 📊 主圖日 K 讀取根數（Issue #1099 PR-2；DEC-156 B：手機預設最近 20 根）。卡片那次讀取（`TWII_CARD_DAYS`）不動；
#: 本值必須等於 `real_canonical.KBAR_VISIBLE_BARS`（測試釘相等；G2F 白名單只為本功能加 `twii_kbar_fact_of` 一個名稱）。
TWII_KBAR_DAYS = 20
#: 📊 主圖可選期間（客戶 R20 具名授權 #1199 7191058929：全裝置 20／60 日；⛔ 120 另案、⛔ 252）。與 `real_canonical.KBAR_DAY_OPTIONS`、view 的 `KBAR_DAY_OPTIONS`
#: 各留一份（本檔不得自 canonical 取新名稱，G2F 精確白名單），由測試釘相等；預設＝第一個＝`TWII_KBAR_DAYS`。
TWII_KBAR_DAY_OPTIONS: tuple[int, ...] = (20, 60)


def _require_kbar_days(days: object) -> int:
    """所選期間必須是 `int` 本身（⛔ bool／float／str／None）且在核准選項內；否則 `ValueError`。
    **先於任何快取／service 讀取**呼叫（fail closed）。"""
    if not (isinstance(days, int) and not isinstance(days, bool) and days in TWII_KBAR_DAY_OPTIONS):
        raise ValueError(f"日 K 期間必須是核准選項 {TWII_KBAR_DAY_OPTIONS} 之一的 int，收到 {days!r}")
    return days


def _code(e: BaseException) -> str:
    """snapshot 只留例外型別名（內部代碼）；契約違反＝固定代碼。訊息全文只進 log（⛔ token／路徑上畫面）。畫面**不放**型別名（`real_canonical._error_text` 一律固定人話句）。"""
    return exception_code(e)


def _type_of_service_error(text: str) -> str:
    """service 的 `error`（`"{型別}: {訊息}"`）→ 只取型別名（正規式＋長度上限）；不符 → `ServiceError`。"""
    head = (text or "").split(":", 1)[0].strip()
    return head if ERROR_CODE_RE.match(head) else "ServiceError"


def _read_twii() -> tuple[TwiiFact | None, str]:
    try:
        from src.services.market_twii_view_service import get_twii_trend_view
        v = get_twii_trend_view(TWII_CARD_DAYS)
        if v.upstream_error:
            print(f"[ui2.real_feed] 台股快取上游最近一次錯誤（只進 log）：{v.upstream_error}")
        if v.error:
            print(f"[ui2.real_feed] 台股讀取說明（只進 log）：{v.error}")
        # B2(DEC-148):三態由 L3 service(TwiiTrendView,經 L0 `shared.upstream_state` 統一判定)給出;feed 只拷貝。
        fact = TwiiFact(
            ok=bool(v.ok), close=tuple(v.close), as_of=v.as_of, is_stale=v.is_stale,
            stale_reason=str(v.stale_reason or ""), age_days=v.age_days,
            has_upstream_error=(v.upstream_state == "FETCH_FAILED"),
            error_type=_type_of_service_error(v.error) if v.failed else "",
            failed=bool(v.failed), source=str(v.source), upstream_state=v.upstream_state,
            as_of_future=v.as_of_future,       # #1202：只拷貝 L3 以單一台北基準日比對的結果（本檔不讀時鐘）
            as_of_ambiguous=bool(v.as_of_ambiguous))   # G-5：只拷貝 L3 的最新日重複判定（本檔不讀序列、不去重）
        validate_twii_fact(fact)                # 讀取期驗契約：違反 → 本事實 Unavailable，另一事實照常
        return fact, ""
    except Exception as e:  # noqa: BLE001 — 讀不到就講出來（§1）：log 全文、snapshot 只留型別名代碼、畫面只放固定句
        print(f"[ui2.real_feed] 台股加權指數讀取失敗：{exception_code(e)}: {e}")
        return None, _code(e)


def _read_twii_kbar(days: int = TWII_KBAR_DAYS):
    """📊 主圖日 K：**第二次**呼叫同一個白名單 service（`with_ohlc=True`；唯讀、單一快照讀取、不快取）。
    `days`＝所選期間（預設 20；非核准值在讀取之前 `ValueError`）。
    與卡片事實隔離：這裡丟例外／契約違反 → 只有日 K 紅色 Unavailable，卡片與位階照常。
    欄位複製與自洽檢查在 `real_canonical.twii_kbar_fact_of()`（純；G2F 白名單明列，見該處說明）；與卡片的同源對帳在 `real_canonical` 映射期。"""
    _require_kbar_days(days)        # 在 try 之外、在 service 讀取之前：非法值不被「讀取失敗」分類吞掉
    try:
        from src.services.market_twii_view_service import get_twii_trend_view
        v = get_twii_trend_view(days, with_ohlc=True)
        if v.ohlc_detail:
            print(f"[ui2.real_feed] 台股日 K 不合格說明（只進 log）：{v.ohlc_error} {v.ohlc_detail}")
        if v.error:
            print(f"[ui2.real_feed] 台股日 K 讀取說明（只進 log）：{v.error}")
        fact = twii_kbar_fact_of(v, error_type=_type_of_service_error(v.error) if v.failed else "", days=days)
        return fact, ""
    except Exception as e:  # noqa: BLE001 — 讀不到就講出來（§1）：log 全文、snapshot 只留型別名代碼、畫面只放固定句
        print(f"[ui2.real_feed] 台股日 K 讀取失敗：{exception_code(e)}: {e}")
        return None, _code(e)


def _read_regime() -> tuple[RegimeFact | None, str]:
    try:
        from src.services.allocation_service import get_macro_regime
        d = get_macro_regime(strict=True, require_valid_risk_cap=True)
        if d.get("file_error"):
            print(f"[ui2.real_feed] 位階契約帶 file_error（不呈現、不影響位階；只進 log）：{d.get('file_error')}")
        fact = RegimeFact(regime=str(d["regime"]), light=str(d["light"]), source=str(d["source"]),
                          is_loaded=bool(d["is_loaded"]), has_file_error=bool(d.get("file_error")))
        validate_regime_fact(fact)              # 讀取期驗契約
        return fact, ""
    except Exception as e:  # noqa: BLE001 — strict：讀壞了 ≠ 未評估；log 全文、snapshot 只留型別名代碼、畫面只放固定句
        print(f"[ui2.real_feed] 市場位階讀取失敗：{exception_code(e)}: {e}")
        return None, _code(e)


def _read_pmi():
    """🗂 台灣 PMI（#1199 r02 R-5）：L3 `tw_pmi_fact_service.get_tw_pmi_fact()`（讀 git 追蹤的本地 `tw_pmi.parquet`；唯讀、
    ⛔ 網路、⛔ 快取、⛔ 寫檔）。與其他事實隔離：例外／契約違反 → 只有 PMI 列紅色不可用，台股／位階／日 K 照常。"""
    try:
        from src.services.tw_pmi_fact_service import get_tw_pmi_fact
        v = get_tw_pmi_fact()
        if v.reason:
            print(f"[ui2.real_feed] 台灣 PMI 不可用原因碼（只進 log）：{v.reason}")
        return pmi_fact_of(v), ""
    except Exception as e:  # noqa: BLE001 — 讀不到就講出來（§1）：log 全文、snapshot 只留型別名代碼、畫面只放固定態
        print(f"[ui2.real_feed] 台灣 PMI 讀取失敗：{exception_code(e)}: {e}")
        return None, _code(e)


def read_real_snapshot(days: int = TWII_KBAR_DAYS) -> RealFeedSnapshot:
    """一次 rerun 的真資料快照（唯讀；台股卡片／市場位階／台股日 K 三個事實各自隔離）。
    `days`＝日 K 所選期間（預設 20＝無參呼叫，行為與期間切換之前相同）；非核准值 → `ValueError`，**先於任何讀取**。"""
    _require_kbar_days(days)
    twii, twii_err = _read_twii()
    regime, regime_err = _read_regime()
    kbar, kbar_err = _read_twii_kbar(days)
    pmi, pmi_err = _read_pmi()
    return RealFeedSnapshot.of(twii, twii_err, regime, regime_err, kbar=kbar, kbar_error=kbar_err, kbar_days=days,
                               pmi=pmi, pmi_error=pmi_err)
