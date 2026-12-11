"""export_stock_db 損益欄口徑標註（Q39／PQ-C4-2，2026-12-11，有意識的接鏈，⛔ 不是漏改）—— `scripts/export_stock_db.py`＋`src/services/fundamental_screener_service.py`（新增 `get_snapshot_release_disclosure`）的還原鏈節。

比照 `tests/test_export_taipei_today_revert_chain.py`：本批只在 `write_fundamentals` 為 stock_fundamentals 新增 `income_basis` 欄
（既有欄名與值不動）。只套一次（idempotent：每組「修後」全 1 次 ⇒ 換回；全 0 次 ⇒ 已被前一掛點換回）。
⛔ 不動 `Z40_REVERT_PAIRS` 本表、不改既有基底 sha、不放寬任何斷言。
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_EXP = 'scripts/export_stock_db.py'

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
_SVC = 'src/services/fundamental_screener_service.py'

EXPORT_INCOME_BASIS_REVERT_PAIRS = {
    _SVC: (
        ('\n\ndef get_snapshot_release_disclosure(*, today=None, refresh: bool = False) -> dict:\n    """快照發布期落差揭露欄(P1 G-B1/G-A;只揭露、不阻擋、不改任何篩選結果)。\n\n    欄位見 `snapshot_release_disclosure`(內部代碼,客戶可見文案另走 Copy Gate)。\n    `today=None` → `date.today()`;快照讀不到 → 沿用 L1 的 FileNotFoundError(fail loud)。\n    """\n    import datetime as _dt\n    from src.compute.screener.snapshot_release_disclosure import snapshot_release_disclosure\n    if refresh:\n        _clear(load_fundamentals_snapshot)\n    current, _prev, meta = load_fundamentals_snapshot()\n    return snapshot_release_disclosure(meta, current, today=today or _dt.date.today())\n',
         ''),
    ),
    _EXP: (
        ('    # Q39(PQ-C4-2):損益欄(revenue/gross_profit/op_income/net_income/eps)為「年初至今累計」,\n    # 新增 income_basis 欄(附加在最後一欄,既有欄位序與值不動);ytd_cumulative＝來源標記自洽,非逐列獨立證明。\n    from shared.income_basis import ytd_basis\n    df["income_basis"] = ytd_basis(cur).reindex(df.index).to_numpy()\n',
         ''),
    ),
}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def export_income_basis_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    pairs = EXPORT_INCOME_BASIS_REVERT_PAIRS.get(rel, ())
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
