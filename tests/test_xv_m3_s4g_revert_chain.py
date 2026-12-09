"""XV-M3-S4g（40·§1.A-3；2026-12-09，有意識的接鏈，⛔ 不是漏改）—— `foreign_flow_fetcher.py` 的還原鏈節。

本 repo 慣例（見 `tests/test_dec074_revert_chain.py`）：每批改到被舊批次 sha 守衛管的檔，就在鏈頭接一節，
把本批改動換回基底（`origin/main` 5a597579，本批開工前）的寫法，舊批次守衛才仍比對各自的基底 sha256。
本批只改 `src/data/macro/foreign_flow_fetcher.py`（拆 public wrapper＋`@st.cache_data` 本體、失敗拋 `_CachedFailure`）。

還原組由 `difflib` 對 `git show 5a597579:<檔>` 與工作樹逐 hunk 產生（最小唯一上下文）；只套一次（idempotent：
每組 `新寫法` 全 1 次 ⇒ 換回；全 0 次 ⇒ 已被前一掛點換回）。基底 sha 寫死以免測試依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_FFF = 'src/data/macro/foreign_flow_fetcher.py'

XV_M3_S4G_BASE_SHA = {_FFF: 'f514f498861dc665bd650b118bf88e0fcb1b8c4c323759c74a6c2c7c7441631e'}

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
XV_M3_S4G_REVERT_PAIRS = {
    _FFF: (
        ('\nfrom shared.fail_cooldown import (CachedFailure as _CachedFailure, FailCooldown as _FailCooldown,\n                                  NO_HIT as _FC_NO_HIT)\nfrom shared.inst_labels import is_finmind_foreign_investor, is_foreign_dealer_label  # 批 Z40 SSOT(L0)\n',
         '\nfrom shared.inst_labels import is_finmind_foreign_investor, is_foreign_dealer_label  # 批 Z40 SSOT(L0)\n'),
        ('\n#: XV-M3-S4g(40·§1.A-3 (b)):外資買賣超抓取失敗退避。冷卻期內同 (days, token) 不重打 FinMind,回同一份失敗值。\n_foreign_flow_fail_cooldown = _FailCooldown()\n\n\ndef fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]:\n',
         '\n@st.cache_data(ttl=TTL_30MIN, show_spinner=False)\ndef fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]:\n'),
        ('def fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]:\n    """抓最近 N 天外資買賣超(走 L1 finmind_client(同 leading_indicators.finmind_get 參數);public wrapper,XV-M3-S4g)。\n\n    抓取**確定失敗**(連線／逾時等例外,或 FinMind 402／429／5xx)時回傳值與原本逐字相同\n    (空 df, `"FinMind 抓取失敗:…"`／`"無資料回傳(可能為非交易日區間)"`),但**不進** st.cache_data\n    (原凍結 TTL_30MIN;§1.A-3 (a)),且 `FAIL_COOLDOWN_SEC` 秒內同一組參數不重打上游(§1.A-3 (b))。\n    確定性結果照舊快取:FinMind 回 200 但空資料、缺類別欄、無 Foreign 類別、成功。簽章、回傳型別不變。`.clear()` 同清兩者。\n    NV:FinMind 其他非暫時性錯誤碼(如 422)與「查無資料」不可區分,維持快取。\n\n',
         'def fetch_foreign_flow_series(days: int, token: str) -> tuple[pd.DataFrame, str]:\n    """抓最近 N 天外資買賣超(複用 leading_indicators.finmind_get)。\n\n'),
        ('    """\n    _key = (str(days), str(token or ""))   # token 只作進程內快取鍵(不寫 log、不進 payload)\n    _hit, _gen = _foreign_flow_fail_cooldown.begin(_key)\n    if _hit is not _FC_NO_HIT:\n        return _hit\n    try:\n',
         '    """\n    try:\n'),
        ('    try:\n        _res = _fetch_foreign_flow_series_body(days, token)\n    except _CachedFailure as _cf:\n        return _foreign_flow_fail_cooldown.fail(_key, _gen, _cf.payload)\n    _foreign_flow_fail_cooldown.success(_key)\n    return _res\n\n\ndef _clear_fetch_foreign_flow_series() -> None:\n    getattr(_fetch_foreign_flow_series_body, "clear", lambda: None)()\n    _foreign_flow_fail_cooldown.clear()\n\n\n@st.cache_data(ttl=TTL_30MIN, show_spinner=False)\ndef _fetch_foreign_flow_series_body(days: int, token: str) -> tuple[pd.DataFrame, str]:\n    """快取本體:確定失敗拋 `_CachedFailure((空 df, 錯誤訊息))`(不入 st.cache_data;wrapper 回該 tuple)。"""\n    _failed: list = []        # finmind_get(failed=…):例外／402／429／5xx 的說明(非空＝確定抓取失敗)\n    try:\n        # XV-M3-S4g:直接走 L1 client(與 `leading_indicators.finmind_get` thin wrapper 同參數 timeout=25／retries=2),\n        # 以取得 `failed=`(例外／402／429／5xx 的說明);wrapper 本身不轉傳 `failed`,不改它以免動到其他檔的還原鏈。\n        from src.data.core.finmind_client import finmind_get as _fm_client\n        end_d = _dt.date.today()\n',
         '    try:\n        from src.data.macro import finmind_get\n        end_d = _dt.date.today()\n'),
        ('        start_d = end_d - _dt.timedelta(days=days + 14)\n        df = _fm_client("TaiwanStockTotalInstitutionalInvestors", data_id="",\n                        start_date=start_d.strftime("%Y%m%d"), end_date=end_d.strftime("%Y%m%d"),\n                        token=token or "", timeout=25, retries=2, failed=_failed)\n    except Exception as e:\n',
         '        start_d = end_d - _dt.timedelta(days=days + 14)\n        df = finmind_get("TaiwanStockTotalInstitutionalInvestors",\n                          "", start_d.strftime("%Y%m%d"),\n                          end_d.strftime("%Y%m%d"), token or "")\n    except Exception as e:\n'),
        ('    except Exception as e:\n        raise _CachedFailure((pd.DataFrame(columns=["date", "foreign_net_yi"]), f"FinMind 抓取失敗:{e}"))\n\n',
         '    except Exception as e:\n        return pd.DataFrame(columns=["date", "foreign_net_yi"]), f"FinMind 抓取失敗:{e}"\n\n'),
        ('    if df is None or df.empty:\n        _payload = (pd.DataFrame(columns=["date", "foreign_net_yi"]), "無資料回傳(可能為非交易日區間)")\n        if _failed:\n            raise _CachedFailure(_payload)       # 回空但實為確定抓取失敗:同值回傳、不入快取\n        return _payload\n\n',
         '    if df is None or df.empty:\n        return pd.DataFrame(columns=["date", "foreign_net_yi"]), "無資料回傳(可能為非交易日區間)"\n\n'),
        ('    return _result, ""\n\n\nfetch_foreign_flow_series.clear = _clear_fetch_foreign_flow_series\n',
         '    return _result, ""\n'),
    ),
}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def xv_m3_s4g_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批（XV-M3-S4g）之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    pairs = XV_M3_S4G_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code            # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_xv_m3_s4g_revert_is_exact_base_source():
    for rel in sorted(XV_M3_S4G_REVERT_PAIRS):
        code = xv_m3_s4g_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == XV_M3_S4G_BASE_SHA[rel], rel


def test_xv_m3_s4g_revert_is_idempotent():
    for rel in sorted(XV_M3_S4G_REVERT_PAIRS):
        once = xv_m3_s4g_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert xv_m3_s4g_revert_for(rel, once) == once, rel
