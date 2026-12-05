"""【測試夾具】舊 `repr(PageVM)` 基準的相容轉換（No-Fake R23.177 S3）。

「市場已接入狀態」測試檔的 `BASE_HASHES`、`tests/test_ui2_twii_kbar.py::_BASE_VM_SHA` 是在「`PageVM` 還有 `is_fake` 欄位、
`PageContext` 還有 `account` 欄位」的時代，對 **Real VM** 的 `repr` 取的雜湊（Real 恆 `is_fake=False`、`account=None`）。
S3 把這兩個欄位自產品 VM 移除，`repr` 因此少兩個字面片段——**內容沒有變**。與其把數十個基準雜湊重新釘一次（那會讓「逐位相同」的證明
失去對照），本函式把新 VM 的 `repr` **補回那兩個恆值片段**，再與**原封不動的舊基準**比對：
舊基準仍綠 ＝ 除了被移除的兩個恆值欄位之外，Real VM 的每一個位元組都與改動前相同。
"""
from __future__ import annotations

import re


def legacy_repr(vm) -> str:
    """新 `repr(PageVM)` → 舊格式（補回 `is_fake=False, ` 與 `account=None, `）。只適用 Real VM（舊值恆為 False／None）。"""
    r = repr(vm)
    if "is_fake=" in r.split("context=", 1)[0] or ", account=" in r:
        raise ValueError("legacy_repr 只適用沒有 is_fake／account 欄位的（產品）VM")
    r, n1 = re.subn(r"(scenario_id='[^']*', )(context=)", r"\1is_fake=False, \2", r, count=1)
    r, n2 = re.subn(r"(, )(kbar=)", r"\1account=None, \2", r, count=1)
    if (n1, n2) != (1, 1):
        raise ValueError(f"repr 格式不符預期，無法補回舊欄位：{(n1, n2)}")
    return r
