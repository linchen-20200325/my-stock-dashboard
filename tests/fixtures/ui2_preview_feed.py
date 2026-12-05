"""【測試夾具】Preview 期 feed：取 FAKE scenario → PageVM（No-Fake R23.177：產品沒有它；只存在於 tests/fixtures）。

⚠️ 不取任何資料、不呼叫任何 service。產品的 VM builder（`vm_common.build_page_vm`）**不接受** FAKE canonical
（`is_fake`／`account` 鍵、`real` 以外的場景 id 都會 ValueError），產品 VM 也沒有 `is_fake`／`account` 欄位；所以夾具：
1. 把 canonical 換成中性標記（`scenario="real"`、去掉 `is_fake`／`account`）交給產品 builder 建 VM；
2. 再在**夾具這一側**蓋上 FAKE 場景 id、FAKE 橫幅，並以子類別 `FakePageVM`／`FakePageContext` 加回 `is_fake`／`account`。
"""
from __future__ import annotations

import dataclasses

from shared.ui2_contract.models import PageContext, PageVM
from shared.ui2_contract.pages import P4_MARKET, PAGE_IDS, SCENARIO_REAL
from src.services.ui2 import market_vm as _market_vm
from src.services.ui2 import skeleton_vm as _skeleton_vm
from src.services.ui2 import vm_common
from tests.fixtures.ui2_fake_contract import (
    ACCOUNT_IDS, PREVIEW_BANNER_TEXT, SCENARIO_COLD, SCENARIO_IDS, AccountVM, FakePageContext, FakePageVM,
)
from tests.fixtures.ui2_scenarios import fake_canonical

DEFAULT_SCENARIO = SCENARIO_COLD


def account_from_canonical(spec: dict) -> AccountVM:
    """（原 `vm_common.account_from_canonical`；產品已無帳戶示意態）"""
    st_ = str(spec["account_state"])
    if st_ not in ACCOUNT_IDS:
        raise ValueError(f"未知帳戶狀態 {st_!r}（允許 {ACCOUNT_IDS}）")
    return AccountVM(account_state=st_, actions=tuple(
        vm_common.cta_from_spec(a, "登入與 Sheet 操作尚未開放") for a in spec["actions"]))


def _neutralize(canonical: dict) -> tuple[dict, str | None, dict | None]:
    """FAKE canonical → (中性 canonical, 原 FAKE 場景 id, account spec)；非 FAKE（例如 Real canonical）原樣放行、不蓋章。"""
    if canonical.get("is_fake"):
        neutral = {k: v for k, v in canonical.items() if k not in ("is_fake", "account")}
        neutral["scenario"] = SCENARIO_REAL            # 產品 builder 唯一接受的場景標記；蓋章時換回 FAKE 場景 id
        return neutral, canonical.get("scenario"), canonical.get("account")
    return canonical, None, None


def _stamp(vm: PageVM, fake_scenario: str | None, account_spec: dict | None) -> PageVM:
    if fake_scenario is None:
        return vm
    ctx = FakePageContext(**{f.name: getattr(vm.context, f.name) for f in dataclasses.fields(PageContext)},
                          account=account_from_canonical(account_spec) if account_spec is not None else None)
    base = {f.name: getattr(vm, f.name) for f in dataclasses.fields(PageVM)}
    base.update(scenario_id=fake_scenario, banner_text=PREVIEW_BANNER_TEXT, context=ctx)
    return FakePageVM(**base, is_fake=True)


def build_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    """夾具版 `vm_common.build_page_vm`：FAKE canonical → 產品 builder（中性標記）→ 夾具蓋 FAKE 章。其餘行為（驗證／ValueError）＝產品 builder。"""
    n, sc, acct = _neutralize(canonical)
    return _stamp(vm_common.build_page_vm(n, top_n=top_n, mode=mode), sc, acct)


def build_market_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    n, sc, acct = _neutralize(canonical)
    return _stamp(_market_vm.build_market_page_vm(n, top_n=top_n, mode=mode), sc, acct)


def build_skeleton_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    n, sc, acct = _neutralize(canonical)
    return _stamp(_skeleton_vm.build_skeleton_page_vm(n, top_n=top_n, mode=mode), sc, acct)


def get_preview_page_vm(page_id: str, scenario_id: str, *, top_n: int | None = None,
                        mode: str | None = None, account: str | None = None) -> PageVM:
    """`top_n`／`mode`＝呈現切片參數（只影響 slice）；`account`＝👤 我的頁 FAKE 帳戶狀態（fake canonical 維度）。"""
    if page_id not in PAGE_IDS:
        raise ValueError(f"unknown page {page_id!r}")
    if scenario_id not in SCENARIO_IDS:
        raise ValueError(f"unknown scenario {scenario_id!r}")
    canonical = fake_canonical(page_id, scenario_id, account=account)
    if page_id == P4_MARKET:
        return build_market_page_vm(canonical, top_n=top_n, mode=mode)
    return build_skeleton_page_vm(canonical, top_n=top_n, mode=mode)
