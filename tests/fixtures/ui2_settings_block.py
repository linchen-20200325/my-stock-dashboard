"""R7-U1（客戶裁示 X；#1199 核准：四組具名守衛基準的必要更新，**改以穩定欄位識別鍵、狀態及內容驗證，不降低強度**）。

🗂 資料頁新增**恰好一個** L1 `settings` 區塊（外觀偏好／通知偏好）。既有 golden／baseline 的**期望值一字不改**；比對前以本模組剔除該區塊，
並要求被剔除者**內容恰為預期**（區塊位置、欄位識別鍵順序、label、capability、狀態、原因句；全頁唯一；位於 `data_overview` 之後）——
即新舊 VM 只差這個新區塊（缺少／重複／內容被改／位置不對 → AssertionError）。⛔ 只剔除不驗證。"""
from __future__ import annotations

import dataclasses

from shared.ui2_contract.models import CapabilityState, PageVM
from src.services.ui2 import data_page as DP

SETTINGS_SECTION_ID = DP.SETTINGS_SECTION_KEY


def assert_settings_block_exact(sec) -> None:
    assert sec.section_id == SETTINGS_SECTION_ID and sec.level == "L1" and sec.title == DP.SETTINGS_SECTION_TITLE, (sec.section_id, sec.level, sec.title)
    assert [f.label for f in sec.fields] == [DP.SETTINGS_LABEL_DISPLAY, DP.SETTINGS_LABEL_NOTIFY], [f.label for f in sec.fields]
    for f in sec.fields:               # 兩欄皆為 capability marker（No-Fake：未接線欄位不帶資料）
        assert f.capability is CapabilityState.NOT_PROVIDED and f.state is None and f.value_text is None, f.label
    assert sec.fields[0].detail == DP.SETTINGS_DISPLAY_REASON and sec.fields[1].detail == DP.SETTINGS_NOTIFY_REASON


def strip_settings_block(vm: PageVM) -> PageVM:
    secs = vm.context.sections
    hit = [s for s in secs if s.section_id == SETTINGS_SECTION_ID]
    assert len(hit) == 1, [(s.section_id, s.level) for s in secs]
    assert_settings_block_exact(hit[0])
    assert secs[0].section_id == "data_overview" and secs[1].section_id == SETTINGS_SECTION_ID, [s.section_id for s in secs]
    return dataclasses.replace(vm, context=dataclasses.replace(vm.context, sections=tuple(s for s in secs if s is not hit[0])))
