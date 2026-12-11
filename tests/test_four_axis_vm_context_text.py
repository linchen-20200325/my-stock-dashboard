"""片B-2（W-R7-S10-COPY-B2）：同碼分情境／分軸的已核字樣＋L15 單位 fail-closed。

只驗「選字」：canonical 碼（ReasonVM.code）與 CountVM.key 不變；狀態／公式／producer 不動。
本人核准 c7543625800。突變牙：移除 ④ ctx／移除 L8·L9 軸參數／放行機器碼單位 → 本檔轉紅。
"""
from __future__ import annotations

import pytest

from shared.ui2_contract.text import TEXT_RISK_CAP_UNDETERMINABLE
from src.compute.health import four_axis_data_health as H
from src.services.ui2 import four_axis_vm as V
from src.services.ui2.four_axis_vm import build_four_axis_vm
from tests.test_four_axis_vm import _axis, _known_good_payload, _real_supply


def _reasons(a):
    return {r.code: r.text for r in a.reasons}


def test_r6_zero_denominator_axis4_uses_zero_text_with_same_code():
    d = _known_good_payload()
    d["axes"][3]["counts"].update(valued_segment_count=0, segment_count=0)
    a = build_four_axis_vm(d).axes[3]
    assert _reasons(a)["denominator_missing"] == "沒有可計算的分母"


def test_r6_unknown_expected_axis1_uses_unknown_text_same_code():
    a = _axis(build_four_axis_vm(_real_supply().to_plain_dict()), H.AXIS_ACQUISITION)
    assert _reasons(a)["denominator_missing"] == "應取得項目數尚未確定，無法計算比例"
    row_texts = [r.text for row in a.rows for r in row.reasons if r.code == "denominator_missing"]
    assert row_texts and set(row_texts) == {"應取得項目數尚未確定，無法計算比例"}


def test_r6_payload_supplied_code_in_axis4_stays_unknown_text():
    """payload 自帶 denominator_missing（非 VM 0／0 附加）→ 仍屬①未知，不冒領④零分母字樣。"""
    d = _known_good_payload()
    d["axes"][3]["counts"].update(valued_segment_count=0, segment_count=0)
    d["axes"][3]["reasons"] = ["denominator_missing"]
    a = build_four_axis_vm(d).axes[3]
    assert _reasons(a)["denominator_missing"] == "應取得項目數尚未確定，無法計算比例"


def test_reason_vm_ctx_fallback_and_unknown_ctx():
    assert V._reason_vm("denominator_missing").text == "應取得項目數尚未確定，無法計算比例"
    assert V._reason_vm("denominator_missing", "nope").text == "應取得項目數尚未確定，無法計算比例"
    assert V._reason_vm("denominator_missing", V.CTX_ZERO_DENOMINATOR).text == "沒有可計算的分母"
    assert V._reason_vm("stale", V.CTX_ZERO_DENOMINATOR).text == V.REASON_TEXT["stale"].text


def test_l8_l9_labels_by_axis_keys_unchanged_and_no_fallback_in_production():
    vm = build_four_axis_vm(_real_supply().to_plain_dict())
    exp = {
        H.AXIS_CORRECTNESS: {"complete_count": "結構檢查完整筆數", "incomplete_count": "結構檢查未完整筆數"},
        H.AXIS_FRESHNESS: {"complete_count": "已判定新鮮度筆數", "incomplete_count": "新鮮度無法判定筆數"},
    }
    for ax, want in exp.items():
        got = {c.key: c.label for c in _axis(vm, ax).counts if c.key in want}
        assert got == want, (ax, got)
    old = {V.LABEL_TEXT["complete_count"].text, V.LABEL_TEXT["incomplete_count"].text}     # 退路字（已判／判不出）
    for ax in (H.AXIS_CORRECTNESS, H.AXIS_FRESHNESS):
        assert not ({c.label for c in _axis(vm, ax).counts} & old), ax                       # ②③ 不走退路


def test_count_vm_without_axis_keeps_today_text():
    assert V._count_vm("complete_count", 1).label == "已判"
    assert V._count_vm("incomplete_count", 1).label == "判不出"
    assert V._count_vm("complete_count", 1, "acquisition").label == "已判"


@pytest.mark.parametrize("unit", ["trading_day", "weekday", "period", "", None, "垃圾"])
def test_l15_unverified_unit_never_leaks_machine_code_nor_full_value(unit):
    d = _real_supply().to_plain_dict()["payload"]
    for it in d["axes"][2]["items"]:
        it["lag_unit"] = unit
        it["lag"] = 3
    for r in _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS).rows:
        c = r.cells[0]
        assert c.key == "lag" and c.value is None and c.text == TEXT_RISK_CAP_UNDETERMINABLE, (unit, c)
        assert not any(w in c.text for w in ("trading_day", "weekday", "period"))


def test_l15_verified_unit_channel_exists(monkeypatch):
    monkeypatch.setitem(V._VERIFIED_LAG_UNIT_TEXT, "weekday", "UNIT_X")
    d = _real_supply().to_plain_dict()["payload"]
    for it in d["axes"][2]["items"]:
        it["lag_unit"], it["lag"] = "weekday", 3
    cells = [r.cells[0] for r in _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS).rows]
    assert cells and all(c.value == 3 and c.text == "3 UNIT_X" for c in cells)


def test_l15_lag_missing_stays_undeterminable():
    d = _real_supply().to_plain_dict()["payload"]
    for it in d["axes"][2]["items"]:
        it["lag"] = None
    for r in _axis(build_four_axis_vm(d), H.AXIS_FRESHNESS).rows:
        assert r.cells[0].value is None and r.cells[0].text == TEXT_RISK_CAP_UNDETERMINABLE
