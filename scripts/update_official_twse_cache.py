#!/usr/bin/env python3
"""scripts/update_official_twse_cache.py — 官方 11672 FMTQIK／11755 快取更新的 CLI 進入點（手動 dispatch 與每日排程共用）。

做的事：依序呼叫兩支 L3 producer（先 FMTQIK、後 11755 的姊妹 producer），每個端點印一行固定格式的結果，並以退出碼回報（取兩者較大者）。
**本檔不直接碰任何取數／解析／檔案模組**（只 import 兩支 producer；`tests/test_twse_openapi_no_production_caller.py` 鎖死此事）。
⚠️ 排程不在本檔：排程只存在於新的每日 workflow；舊的手動 workflow 維持只有 `workflow_dispatch`。`--dry-run` 只判定（不 GET、不寫帳、不寫快取、不寫日快照）。

端點失敗語意（STK-TWSE-OPENAPI-AUTO，AI2 裁量 5；寫成測試）：
- 任一端點被拒絕（HTTP 403／429 等 L1 的 `rejected`）或連線層失敗（L1 無法區分「連線被拒」與逾時／5xx，一律保守視為同類）→ **當日兩端點全停**：
  後面的端點不取數、不記帳（印 `skipped_other_endpoint_stopped`）；前一支 producer 若同日早已留下 `rejected`／`transient`／`refused` 帳本，也視為同日已停。
- 單一端點的資料被嚴格解析判為 `no_data`／`invalid_data` → **只該端點**記缺值；另一端點照常執行，各自每台北日 ≤1 次。
- 每個端點都只有一次 GET、不重試、不 sleep（單次嘗試的保證在各 producer 與 L1）。

日快照（F）：FMTQIK 取數並寫檔成功後，本檔呼叫 11755 姊妹檔提供的 `snapshot_fmtqik_day`，以該輪結果的資料日 `as_of`（不是取數日）補寫 write-once 日快照（不動 FMTQIK producer）；
11755 的日快照由其 producer 自己寫（同樣以資料日 `as_of` 為檔名）。台股休市的平日取數日≠`as_of`，同一份原文不會以不同日期重複寫入。

退出碼：0＝成功或刻意不動作；1＝這一輪嘗試了但沒有取得可用資料；2＝fail closed（沒取數／寫入失敗／顯名條目未就位，需人工看）。

用法::

    python scripts/update_official_twse_cache.py --dry-run
    python scripts/update_official_twse_cache.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.services.official_twse_cache_producer import STATUS_FETCH_FAILED, STATUS_REJECTED, run_fmtqik_cache_update  # noqa: E402
from src.services.official_twse_mi5mins_cache_producer import (  # noqa: E402
    EXIT_FAIL_CLOSED, SNAPSHOT_CREATED, SNAPSHOT_EXISTS, run_mi5mins_cache_update, snapshot_fmtqik_day,
)

#: 同日「已停」的判定：本輪被拒絕／連線層失敗，或同日早先的帳本已留下這類結果（`already_attempted_today`／`ledger_changed_after_claim` 的 `prior_outcome`）。
_STOP_STATUSES = frozenset({STATUS_REJECTED, STATUS_FETCH_FAILED})
_STOP_PRIOR_OUTCOMES = frozenset({"rejected", "transient", "refused"})
_CARRY_STATUSES = frozenset({"already_attempted_today", "ledger_changed_after_claim"})
SKIPPED_STATUS = "skipped_other_endpoint_stopped"


def _line(result: object, prefix: str = "official_twse_cache", extra: tuple = ()) -> str:
    """固定欄位的一行摘要（只含固定短碼與資料日／筆數；⛔ 不含任何遠端文字或例外原文）。"""
    fields = [("status", result.status), ("taipei_day", result.taipei_day), ("attempted", result.attempted),
              ("outcome", result.outcome), ("wrote_cache", result.wrote_cache), ("ledger_recorded", result.ledger_recorded),
              ("as_of", result.as_of), ("n_rows", result.n_rows), ("prior_outcome", result.prior_outcome), ("reason", result.reason), *extra]
    return f"{prefix} " + " ".join(f"{k}={v}" for k, v in fields)


def day_is_stopped(result: object) -> bool:
    """這個端點的結果是否代表「當日全停」（本輪被拒絕／連線層失敗，或同日早先的帳本留下同類結果）。"""
    status = getattr(result, "status", None)
    if status in _STOP_STATUSES:
        return True
    return status in _CARRY_STATUSES and getattr(result, "prior_outcome", None) in _STOP_PRIOR_OUTCOMES


def main(argv: list[str] | None = None, *, runner: object = None, mi5mins_runner: object = None, snapshot: object = None) -> int:
    ap = argparse.ArgumentParser(description="更新官方 FMTQIK／11755 本地快取（每個端點每台北日最多一次 GET；專案自設保守限頻，非官方規定）")
    ap.add_argument("--dry-run", action="store_true", help="只判定：不 GET、不寫帳本、不寫快取、不寫日快照")
    ap.add_argument("--catch-up", action="store_true",
                    help="補抓模式（預設關；Q36）：僅在已證的非營業日（週末／休市）補「最近一個應發布營業日」；營業日（含 17:00 前早晨）不取、不補昨日；"
                         "營業曆無法證明、快取無法驗證＝不取；每端點每執行台北日最多一次 GET 的帳本閘門不變（尚未接線營業曆時一律 calendar_unverified）")
    args = ap.parse_args(argv)
    # 預設（production）：兩支 producer＋日快照都用真的；測試注入 `runner` 而不注入 `mi5mins_runner`＝只跑第一個端點（沿用舊測試的形狀）。
    production = runner is None and mi5mins_runner is None
    run_first = run_fmtqik_cache_update if runner is None else runner
    run_second = run_mi5mins_cache_update if production else mi5mins_runner
    take_snapshot = snapshot_fmtqik_day if (production and snapshot is None) else snapshot

    _kw = {"catch_up": True} if args.catch_up else {}   # 未指定時呼叫形狀與修前逐位相同（測試注入的假 runner 不需認得新參數）
    first = run_first(dry_run=args.dry_run, **_kw)
    print(_line(first))
    code = first.exit_code
    if take_snapshot is not None and not args.dry_run and getattr(first, "wrote_cache", False) and first.as_of:
        snap = take_snapshot(first.as_of)
        print(f"official_twse_snapshot endpoint=fmtqik as_of={first.as_of} status={snap}")
        if snap not in (SNAPSHOT_CREATED, SNAPSHOT_EXISTS):
            code = max(code, EXIT_FAIL_CLOSED)
    if run_second is None:
        return code
    if day_is_stopped(first):
        print(f"official_twse_mi5mins status={SKIPPED_STATUS}")
        return code
    second = run_second(dry_run=args.dry_run, **_kw)
    print(_line(second, "official_twse_mi5mins", (("snapshot", getattr(second, "snapshot", None)),)))
    return max(code, second.exit_code)


if __name__ == "__main__":
    sys.exit(main())
