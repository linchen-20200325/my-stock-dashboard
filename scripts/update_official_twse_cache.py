#!/usr/bin/env python3
"""scripts/update_official_twse_cache.py — 官方 11672 FMTQIK 快取更新的 CLI 進入點（P1 第一切片 S1；手動 dispatch／本機執行）。

只做一件事：呼叫 L3 `official_twse_cache_producer.run_fmtqik_cache_update`，印出一行固定格式的結果，並以退出碼回報。
**本檔不直接碰任何取數／解析／檔案模組**（只 import producer；`tests/test_twse_openapi_no_production_caller.py` 鎖死此事）。
⚠️ 沒有排程：workflow 只有 `workflow_dispatch`；`--dry-run` 只判定（不 GET、不寫帳、不寫快取）。

退出碼（見 producer `EXIT_CODE_BY_STATUS`）：0＝成功或刻意不動作；1＝這一輪嘗試了但沒有取得可用資料；2＝fail closed（沒取數／寫入失敗，需人工看）。

用法::

    python scripts/update_official_twse_cache.py --dry-run
    python scripts/update_official_twse_cache.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.services.official_twse_cache_producer import run_fmtqik_cache_update  # noqa: E402


def _line(result: object) -> str:
    """固定欄位的一行摘要（只含固定短碼與資料日／筆數；⛔ 不含任何遠端文字或例外原文）。"""
    fields = [("status", result.status), ("taipei_day", result.taipei_day), ("attempted", result.attempted),
              ("outcome", result.outcome), ("wrote_cache", result.wrote_cache), ("ledger_recorded", result.ledger_recorded),
              ("as_of", result.as_of), ("n_rows", result.n_rows), ("prior_outcome", result.prior_outcome), ("reason", result.reason)]
    return "official_twse_cache " + " ".join(f"{k}={v}" for k, v in fields)


def main(argv: list[str] | None = None, *, runner: object = None) -> int:
    ap = argparse.ArgumentParser(description="更新官方 FMTQIK 本地快取（每台北日最多一次 GET；專案自設保守限頻，非官方規定）")
    ap.add_argument("--dry-run", action="store_true", help="只判定：不 GET、不寫帳本、不寫快取")
    args = ap.parse_args(argv)
    run = run_fmtqik_cache_update if runner is None else runner
    result = run(dry_run=args.dry_run)
    print(_line(result))
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
