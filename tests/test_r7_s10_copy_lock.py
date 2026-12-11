"""tests/test_r7_s10_copy_lock.py — R7-S10-COPY 逐字鎖（W-PROD-R7-S10-COPY-LOCK）。

把 `src/services/ui2/four_axis_vm.py` 的 REASON_TEXT／LABEL_TEXT 中「已確認等於已核文案」的 74 鍵逐字釘住（69＋片B 5）。
期望值**寫死在本檔**（不從對照表 md 動態讀，避免文件改了測試跟著一起綠）。來源：
  * 22 鍵（`_GPT_APPROVED`）：GPT 產品 Copy 審查 c7479834491（取代字樣，逐字）＋客戶 A3 c7480644972 授權；
  * 47 鍵（`_ORIGINAL_APPROVED`）：#1418 PR 本文原稿（「未列改寫者產品語意接受原稿」，c7479834491 統括接受）。
「HOLD 待裁」3 鍵（`_HOLD_PENDING_RULING`）：字樣雖已核，但與 VM 機器語意不符，待 GPT／客戶裁示，**不釘**；
排除清單必須恰好是這 3 鍵（多一鍵或少一鍵皆紅），且 74＋3＝全部 78 鍵（新增／刪除鍵亦紅）。
⛔ 改任一鍵字樣＝改已核 Copy，須重新取得核准；本檔不放行 draft 旗標變更，也不碰 R7 §10 L76（已以本人核准 c7543625800 取代原第 5 點候選四句；舊四句僅歷史）。
"""
from __future__ import annotations

from src.services.ui2 import four_axis_vm as vm

_GPT_APPROVED: dict = {
    "no_denominators": "尚未定義應取得的資料項目",
    "invalid_denominator_object": "應取得項目資料格式不符",
    "denominator_zero": "應取得項目數為0，無法計算比例",
    "denominator_invalid": "應取得項目數格式不符",
    "acquired_missing": "已取得項目數未知",
    "acquired_invalid": "已取得項目數格式不符",
    "acquired_exceeds_denominator": "已取得項目數超過應取得項目數",
    "acquired_container_invalid": "已取得項目資料格式不符",
    "digest_coverage_missing": "分析覆蓋紀錄缺漏",
    "value_not_finite": "數值無效（非有限數）",
    "frequency_out_of_scope": "非日頻資料，不在本次檢查範圍",
    "r2_declared_totals_missing": "盤點檔未記載總數",
    "r2_row_count_mismatch": "盤點列數與記載總數不符",
    "r2_row_ids_mismatch": "盤點列代號與記載清單不符",
    "registry_count_mismatch": "登記數與盤點記載總數不符",
    "used_not_bool": "段落使用標記格式不符",
    "withheld_reason_missing": "缺少未採用原因",
    "withheld_reason_invalid": "未採用原因無法辨識",
    "scope_unexpected": "檢查範圍缺漏或不符",
    "axis_aggregate_rule_undefined": "整體判定規則尚未核定，僅顯示各項狀態",
    "denominator_count": "應取得項目數",
    "fresh_count": "符合時效",
}

_ORIGINAL_APPROVED: dict = {
    "threshold_not_decided": "門檻尚未核定",
    "invalid_source_id": "來源代號格式不符",
    "duplicate_source_id": "來源代號重複",
    "digest_coverage_invalid": "分析覆蓋資料格式不符",
    "segments_incomplete": "分段資料不齊",
    "segment_invalid": "分段資料自相矛盾或格式不符",
    "records_missing": "沒有逐筆紀錄",
    "field_missing": "必要欄位缺漏",
    "rights_unverified": "權利尚未核定，不放行",
    "as_of_missing": "缺資料日",
    "calendar_unavailable": "交易日曆不可用",
    "lag_unknown_calendar": "休市表有缺口，落後天數不明",
    "as_of_invalid": "資料日格式不符或晚於評估日",
    "ratio_out_of_range": "比例超出合理範圍",
    "registry_missing": "登記清單缺漏",
    "inventory_missing": "盤點清單缺漏",
    "duplicate_row_id": "盤點列代號重複",
    "r2_inventory_unreadable": "盤點檔無法讀取",
    "r2_section_missing": "盤點檔缺少必要章節",
    "r2_row_malformed": "盤點列格式不符",
    "as_of_not_provided": "呼叫端未提供資料日",
    "measured_commit_not_provided": "呼叫端未提供量測版本",
    "used_with_withheld_reason": "段落同時標示使用與拒用",
    "no_stamp": "缺資料戳記",
    "stale": "資料過期",
    "fetch_failed": "取得失敗",
    "undetermined": "無法判定",
    "not_loaded": "尚未載入",
    "partial": "僅部分取得",
    "payload_invalid": "四軸資料結構不符，無法讀取",
    "axis_missing": "缺少此軸資料",
    "axis_invalid": "此軸資料結構不符",
    "judgement_invalid": "判定欄位缺漏或格式不符",
    "reasons_missing": "無法判定但未附原因",
    "counts_missing": "計數缺漏或格式不符",
    "item_invalid": "明細列格式不符",
    "acquisition": "取得完整度",
    "freshness": "新鮮度（日頻）",
    "onebrain_completeness": "OneBrain 分析完整度",
    "acquired_count": "已取得",
    "missing_count": "缺漏數",
    "out_of_scope_count": "範圍外",
    "stale_count": "過期",
    "segment_count": "總段數",
    "daily_trading_day_only": "僅日頻交易日",
}

#: 片B 5 鍵（本人逐字核准 c7543625800＋GPT 候選 c7543557593；僅文案）。L15 `lag` **僅標籤**，單位路徑（`str(lag)+lag_unit` 外露機器碼）仍 HOLD。
_BOARD_B_APPROVED: dict = {
    "pit_violation": "資料不符合時點規則",
    "valued_segment_count": "已採用的分析段數",
    "lag": "延遲",
    "valued": "段落是否採用",
    "segment_valued_ratio_only": "僅計段落採用比例（非分析完整度）",
}

#: S3（GPT 直接回答 c7581270667 17:23Z；**正式 Copy 仍待本人 Gate**）：②標題去「（權利未核）」＝權利改由 rights_unverified 獨立揭露；
#: ② scope 改為「僅核欄位與數值結構，尚未核對內容」；③ 無已核 policy 的原因字樣。⛔ 含 FORBIDDEN_WORDS（正確／通過）。
_S3_GPT_DIRECT: dict = {
    "correctness": "結構檢查",
    "structural_only": "僅核欄位與數值結構，尚未核對內容",
    "freshness_policy_unbound": "尚無已核准的新鮮度門檻",
}

#: 仍 HOLD（同碼分情境，需 VM 結構改動＝另原 Gate）：R6 denominator_missing（①／④）、L8 complete_count、L9 incomplete_count（②／③）。
_HOLD_PENDING_RULING = frozenset({"denominator_missing", "complete_count", "incomplete_count"})


def _all_text() -> dict:
    out = {}
    for d in (vm.REASON_TEXT, vm.LABEL_TEXT):
        for k, v in d.items():
            out[k] = v.text
    return out


def test_counts_are_22_47_5_3():
    assert len(_BOARD_B_APPROVED) == 5
    assert (len(_GPT_APPROVED), len(_ORIGINAL_APPROVED), len(_HOLD_PENDING_RULING), len(_S3_GPT_DIRECT)) == (22, 45, 3, 3)
    assert not (set(_GPT_APPROVED) & set(_ORIGINAL_APPROVED))
    assert not ((set(_GPT_APPROVED) | set(_ORIGINAL_APPROVED) | set(_BOARD_B_APPROVED) | set(_S3_GPT_DIRECT)) & _HOLD_PENDING_RULING)
    assert not (set(_S3_GPT_DIRECT) & (set(_GPT_APPROVED) | set(_ORIGINAL_APPROVED) | set(_BOARD_B_APPROVED)))
    assert not (set(_BOARD_B_APPROVED) & (set(_GPT_APPROVED) | set(_ORIGINAL_APPROVED)))


def test_locked_74_keys_are_verbatim_approved_copy():
    cur = _all_text()
    expected = {**_GPT_APPROVED, **_ORIGINAL_APPROVED, **_BOARD_B_APPROVED, **_S3_GPT_DIRECT}
    wrong = {k: (cur.get(k), v) for k, v in expected.items() if cur.get(k) != v}
    assert wrong == {}, f"已核 Copy 被改動（鍵: (現行, 已核)）：{wrong}"


def test_hold_list_is_exactly_the_remaining_3_keys():
    cur = _all_text()
    assert set(cur) - set(_GPT_APPROVED) - set(_ORIGINAL_APPROVED) - set(_BOARD_B_APPROVED) - set(_S3_GPT_DIRECT) == set(_HOLD_PENDING_RULING), (
        "排除清單必須恰好等於『未鎖定的鍵』；新增／刪除／移動鍵須重新核准")
    assert len(cur) == 78


def test_hold_keys_still_exist_and_are_not_silently_changed_in_kind():
    cur = _all_text()
    for k in _HOLD_PENDING_RULING:
        assert k in cur and isinstance(cur[k], str) and cur[k].strip(), k


def test_draft_flags_untouched_here():
    # 本檔不翻 draft；僅確認現況仍為 draft（既有 tests/test_four_axis_vm.py 為主守衛，這裡不放寬）
    assert vm.REASON_TEXT_DRAFT is True


# ── 片B-2：同碼分情境／分軸字樣（本人核准 c7543625800；逐字寫死）──────────────────────────
_CONTEXT_REASON_EXPECTED: dict = {("denominator_missing", "zero_denominator"): "沒有可計算的分母"}
_AXIS_LABEL_EXPECTED: dict = {
    ("correctness", "complete_count"): "結構檢查完整筆數",
    ("correctness", "incomplete_count"): "結構檢查未完整筆數",
    ("freshness", "complete_count"): "已判定新鮮度筆數",
    ("freshness", "incomplete_count"): "新鮮度無法判定筆數",
}


def test_b2_context_and_axis_texts_verbatim_and_complete():
    assert {k: v.text for k, v in vm._CONTEXT_REASON_TEXT.items()} == _CONTEXT_REASON_EXPECTED
    assert {k: v.text for k, v in vm._AXIS_LABEL_TEXT.items()} == _AXIS_LABEL_EXPECTED
    assert all(v.draft is True for v in (*vm._CONTEXT_REASON_TEXT.values(), *vm._AXIS_LABEL_TEXT.values()))
    assert vm.REASON_TEXT["denominator_missing"].text == "應取得項目數尚未確定，無法計算比例"        # ① 基字
    # 退路維持現舊字（未帶軸時行為同今日）；鍵集合不變（77）
    assert vm.LABEL_TEXT["complete_count"].text == "已判" and vm.LABEL_TEXT["incomplete_count"].text == "判不出"
    assert len(_all_text()) == 78


def test_b2_verified_lag_units_empty_no_machine_code_allowed():
    assert vm._VERIFIED_LAG_UNIT_TEXT == {}        # 無已核單位字串；「交易日／平日」未核，不得當正式字樣


def test_s3_direct_copy_avoids_forbidden_words_and_stays_draft():
    for t in _S3_GPT_DIRECT.values():
        assert "正確" not in t and "通過" not in t
    assert vm.REASON_TEXT["freshness_policy_unbound"].draft is True


def test_h6_denominator_missing_is_distinct_from_true_zero_and_names_no_ratio():
    """GPT 定稿（#1199 c7581270667）：H6「應取得項目數尚未確定，無法計算比例」與真零（denominator_zero／零分母情境）分立，不得相同、不得補 0。"""
    miss = vm.REASON_TEXT["denominator_missing"].text
    assert miss == "應取得項目數尚未確定，無法計算比例"
    assert miss not in (vm.REASON_TEXT["denominator_zero"].text, vm._CONTEXT_REASON_TEXT[("denominator_missing", vm.CTX_ZERO_DENOMINATOR)].text)
    assert "0" not in miss and "為0" not in miss
