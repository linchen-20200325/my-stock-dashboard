"""【測試夾具】Preview 期 feed：取 FAKE scenario → PageVM（No-Fake R23.177：產品沒有它；只存在於 tests/fixtures）。

⚠️ 不取任何資料、不呼叫任何 service。產品的 VM builder（`vm_common.build_page_vm`）**不接受** FAKE canonical
（`is_fake` 會 ValueError、FAKE 場景 id 會 ValueError）；所以夾具先把 canonical 換成中性標記交給產品 builder 建 VM，
再在**夾具這一側**蓋上 FAKE 場景 id、FAKE 橫幅與 `is_fake` 旗標。
"""
from __future__ import annotations

import dataclasses

from shared.ui2_contract.models import PageVM
from shared.ui2_contract.pages import P4_MARKET, PAGE_IDS, SCENARIO_COLD, SCENARIO_IDS
from shared.ui2_contract.text import PREVIEW_BANNER_TEXT
from src.services.ui2 import market_vm as _market_vm
from src.services.ui2 import skeleton_vm as _skeleton_vm
from src.services.ui2 import vm_common
from tests.fixtures.ui2_scenarios import fake_canonical

DEFAULT_SCENARIO = SCENARIO_COLD
_NEUTRAL_SCENARIO = "fixture"          # 產品 builder 看到的場景標記（既不是 real、也不在 FAKE 場景 id 內）


def _neutralize(canonical: dict) -> tuple[dict, str | None]:
    """FAKE canonical → (中性 canonical, 原 FAKE 場景 id)；非 FAKE（例如 Real canonical）原樣放行、不蓋章。"""
    if canonical.get("is_fake"):
        return dict(canonical, is_fake=False, scenario=_NEUTRAL_SCENARIO), canonical.get("scenario")
    return canonical, None


def _stamp(vm: PageVM, fake_scenario: str | None) -> PageVM:
    if fake_scenario is None:
        return vm
    return dataclasses.replace(vm, scenario_id=fake_scenario, banner_text=PREVIEW_BANNER_TEXT, is_fake=True)


def build_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    """夾具版 `vm_common.build_page_vm`：FAKE canonical → 產品 builder（中性標記）→ 夾具蓋 FAKE 章。其餘行為（驗證／ValueError）＝產品 builder。"""
    n, sc = _neutralize(canonical)
    return _stamp(vm_common.build_page_vm(n, top_n=top_n, mode=mode), sc)


def build_market_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    n, sc = _neutralize(canonical)
    return _stamp(_market_vm.build_market_page_vm(n, top_n=top_n, mode=mode), sc)


def build_skeleton_page_vm(canonical: dict, *, top_n: int | None = None, mode: str | None = None) -> PageVM:
    n, sc = _neutralize(canonical)
    return _stamp(_skeleton_vm.build_skeleton_page_vm(n, top_n=top_n, mode=mode), sc)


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
