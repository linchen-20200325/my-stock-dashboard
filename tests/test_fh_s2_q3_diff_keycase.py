"""Q3（FH-DIFF-MODULE-KEYCASE 特徵化；tests-only，不改接線）：`fin_health_diff._walk_statuses` 掃的模組鍵是
首字大寫（`Survival_Module`…），但 `analyze_financial_health` 的真實輸出鍵是小寫（`survival_module`…）
→ 真實輸出只會掃到 TopLevel 三燈號，6 個模組的逐項狀態全被忽略。
本檔：①特徵化現況 ②大寫輸入的正控 ③目標行為以 `xfail(strict=True)` 登記（修好時 XPASS 會變紅，提醒移除標記）。
全離線、合成資料；作者自跑，未經第二組驗證。"""
from __future__ import annotations

import pytest

import src.services.financial_health_engine as FHE
from src.compute.health.fin_health_diff import _FH_MODULES, _walk_statuses
from tests.test_dh_fin_health_cf_s1_missing import BASE


def _real() -> dict:
    return FHE.analyze_financial_health("", "9", dict(BASE))


def test_real_engine_output_uses_lowercase_module_keys():
    out = _real()
    assert {"survival_module", "financial_structure_module"} <= set(out)
    assert not any(m in out for m in _FH_MODULES)               # 大寫鍵一個都沒有


def test_characterization_real_output_only_yields_toplevel_lights():
    walked = _walk_statuses(_real())
    assert walked, "至少有 TopLevel 燈號"
    assert {mod for mod, _ in walked} == {"TopLevel"}             # 現況：6 模組逐項狀態全未被掃到


def test_positive_control_capitalized_keys_are_walked():
    cap = {"Survival_Module": {"Cash_Ratio": {"Value": "30%", "Status": "Pass"}}}
    assert _walk_statuses(cap) == {("Survival_Module", "Cash_Ratio"): "Pass"}


@pytest.mark.xfail(strict=True, reason="FH-DIFF-MODULE-KEYCASE：真實輸出（小寫鍵）的模組狀態應被掃到；修好後移除本標記")
def test_target_real_output_module_statuses_should_be_walked():
    walked = _walk_statuses(_real())
    assert any(mod != "TopLevel" for mod, _ in walked)
