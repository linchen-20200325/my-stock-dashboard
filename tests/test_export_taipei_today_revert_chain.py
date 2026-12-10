"""export_stock_db 台北今日基準（2026-12-10，有意識的接鏈，⛔ 不是漏改）—— `scripts/export_stock_db.py` 的還原鏈節。

本 repo 慣例（見 `tests/test_xv_m3_s4g_revert_chain.py`）：每批改到被舊批次 sha 守衛管的檔，就在鏈頭接一節，
把本批改動換回修前寫法，舊批次守衛才仍比對各自的基底 sha256。本批只在 `scripts/export_stock_db.py` 新增 `_taipei_today()`
並讓 `write_macro_tw_pmi` 把它傳給 `_tw_pmi_freshness_gate(today=)`。只套一次（idempotent：每組「修後」全 1 次 ⇒ 換回；全 0 次 ⇒ 已被前一掛點換回）。
"""
from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_EXP = 'scripts/export_stock_db.py'

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
EXPORT_TAIPEI_REVERT_PAIRS = {
    _EXP: (
        ('def _taipei_today() -> "datetime.date":\n    """台北今日（L0 `taipei_tz`；台灣無 DST）。供月頻新鮮度基準日注入，⛔ 不用 runner（UTC）的 `date.today()`。"""\n    from shared.twii_ohlc_contract import taipei_tz\n    return datetime.now(taipei_tz()).date()\n\n\n',
         ''),
        ('    # 基準日＝台北今日：本 cron 為 UTC 21:00（台北 05:00），runner 的 date.today() 比台北少 1 天，\n    # 不注入會在發布期邊界日把「已落後 1 期」誤判成當期而外送過期良值。\n    ok, msg = _tw_pmi_freshness_gate(d, today=_taipei_today())\n',
         '    ok, msg = _tw_pmi_freshness_gate(d)\n'),
    ),
}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def export_taipei_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批之前的寫法（無 pair 則原樣；只套一次）。"""
    # 📌 Q21(a′)（有意識的接鏈，⛔ 不是漏改）：最新一批（EXCLUDED_RIGHTS／缺表 fail-loud）先換回；⛔ 不動本表與基底 sha。
    from tests.test_export_excluded_rights_revert_chain import export_rights_revert_for
    code = export_rights_revert_for(file_path, code)
    rel = _rel(file_path)
    pairs = EXPORT_TAIPEI_REVERT_PAIRS.get(rel, ())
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
