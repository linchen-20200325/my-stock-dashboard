"""【測試夾具】FAKE 軸的詞彙與型別（No-Fake R23.177：產品 L0 `shared/ui2_contract` 已不含它們；只存在於 tests/fixtures）。

原本住在產品 L0 的 FAKE 專用定義，逐字搬來（值未改）：
- `pages.py`：`FEED_FAKE`／`FEED_IDS`、`SCENARIO_*`（除 `SCENARIO_REAL`，它是 Real 軸，仍在產品）、`ACCOUNT_*`；
- `text.py`：`PREVIEW_BANNER_TEXT`／`PREVIEW_BANNER_NOTE`、`FAKE_SOURCE_PREFIX`；
- `models.py`：`AccountVM`、`PageVM.is_fake`、`PageContext.account` —— 產品 VM 不再有這些欄位；夾具以**子類別**把它們加回夾具 VM
  （`FakePageContext.account`、`FakePageVM.is_fake`），產品的 view／builder 只讀基底欄位，因此不受影響。
⛔ 不得被產品 import（守衛 `tests/test_no_fake_in_product.py`）。
"""
from __future__ import annotations

from dataclasses import dataclass

from shared.ui2_contract.models import CtaVM, PageContext, PageVM

# ── pages.py ──
#: Preview 場景（fake／scenario）。
SCENARIO_COLD = "cold"
SCENARIO_LOADED = "loaded"
SCENARIO_MISSING = "missing"
SCENARIO_STALE = "stale"
SCENARIO_UNAVAILABLE = "unavailable"
SCENARIO_NOT_EVALUATED = "not_evaluated"
SCENARIO_IDS: tuple[str, ...] = (
    SCENARIO_COLD, SCENARIO_LOADED, SCENARIO_MISSING,
    SCENARIO_STALE, SCENARIO_UNAVAILABLE, SCENARIO_NOT_EVALUATED,
)
FEED_FAKE = "fake"
FEED_REAL = "real"                      # 與產品 `shared.ui2_contract.pages.FEED_REAL` 同值（供舊 `FEED_IDS` 斷言原樣使用）
FEED_IDS: tuple[str, ...] = (FEED_FAKE, FEED_REAL)
#: 👤 我的頁帳戶狀態（FAKE 連線事實；非資料語意）。
ACCOUNT_SIGNED_OUT = "signed_out"
ACCOUNT_SIGNED_IN = "signed_in"
ACCOUNT_UNAVAILABLE = "unavailable"
ACCOUNT_IDS: tuple[str, ...] = (ACCOUNT_SIGNED_IN, ACCOUNT_SIGNED_OUT, ACCOUNT_UNAVAILABLE)

# ── text.py ──
PREVIEW_BANNER_TEXT = "示意資料（FAKE）"
PREVIEW_BANNER_NOTE = "非真實行情、持股或建議"
#: 資料來源欄位的 FAKE 前綴（避免 fake 值被誤認為真來源）。
FAKE_SOURCE_PREFIX = "FAKE"


# ── models.py ──
@dataclass(frozen=True)
class AccountVM:
    """👤 我的頁帳戶／登入切換 skeleton（FAKE；⛔ 真 Google OAuth／Sheet 讀寫）。`account_state`＝signed_out／signed_in／unavailable。"""

    account_state: str
    actions: tuple[CtaVM, ...]


@dataclass(frozen=True)
class FakePageContext(PageContext):
    account: AccountVM | None = None        # 👤 我的頁專用（FAKE）


@dataclass(frozen=True)
class FakePageVM(PageVM):
    is_fake: bool = True
