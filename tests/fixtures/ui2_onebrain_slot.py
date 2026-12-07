"""R6-UI-S3-b（客戶 c7471691237 F=A；Active Contract §14⑤）：🎯／👤 頁底新增**恰好一個** L1 `onebrain` 槽（`⬜ 此功能尚未開放`）。

既有 golden／baseline 的**期望值一字不改**；比對前以本模組剔除該槽，並要求「剔除的恰為 1 個、L1、全頁唯一、位於最後」——
即新舊 VM 只差這個新槽（缺少／重複／非 L1／不在最後 → AssertionError）。"""
from __future__ import annotations

import dataclasses

from shared.ui2_contract.models import PageVM

ONEBRAIN_SECTION_ID = "onebrain"


def strip_onebrain_slot(vm: PageVM) -> PageVM:
    secs = vm.context.sections
    hit = [s for s in secs if s.section_id == ONEBRAIN_SECTION_ID]
    assert len(hit) == 1 and hit[0].level == "L1", [(s.section_id, s.level) for s in hit]
    assert secs[-1].section_id == ONEBRAIN_SECTION_ID, "OneBrain 槽必須是 VM 最後一個區塊"
    return dataclasses.replace(vm, context=dataclasses.replace(vm.context, sections=tuple(secs[:-1])))
