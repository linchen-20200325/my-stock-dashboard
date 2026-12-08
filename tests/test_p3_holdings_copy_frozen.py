"""個人持股唯讀接入 —— 21 項外露字樣（`holdings_auth.DRAFT_TEXTS`）逐字凍結守衛（O1-1315-NB-6）。

凍結對象與依據
────────────────────────────────────────────────────────────────
`shared/ui2_contract/holdings_auth.py` 的 19 個字樣常數（15 個原因／按鈕／狀態字樣＋4 個持股列文字模板片段）。
核准依據：GPT 產品總管 c7428458251 §B 核准「#1315 現行 head 的 19 個 DRAFT_TEXTS」（2026-12-05）。
字樣值取自 main（91fb8e0b）現值；`git log --follow -- shared/ui2_contract/holdings_auth.py` 只有 c9437dac（#1315）
一個提交，即核准時的 head 與 main 此檔內容相同（BACKLOG O1-1315-NB-6 亦記載兩個 head 此檔逐位元相同）。

既有缺口：`test_p3_holdings_policy.py` 只守「`DRAFT_TEXTS` 與實際常數集合一致」，不守字樣本身
（改一個字、整批同步改動測試仍全綠）。本檔補上「常數名 → 字面值」逐項相等。

R7-ES-S1（客戶方案 X，#1199 c7498997731）：19→21。新增兩項皆為 GPT c7479834491 已核原句（Q3 全部格式不符、Q6 保守句），
逐字凍結；其餘 19 項一字未動。

⛔ 若要改任何一項字樣（含新增、刪除、改常數名），須重新取得核准；**不得只改本測試**。
"""
from __future__ import annotations

import pytest

from shared.ui2_contract import holdings_auth as H

#: 常數名 → 核准字面值（GPT c7428458251 §B 核准的 19 項＋R7-ES-S1 追加的 2 項＝21）。
APPROVED_COPY: dict[str, str] = {
    # 原因／狀態句
    "DRAFT_TEXT_RELOGIN": "請重新登入",
    "DRAFT_TEXT_NOT_OWNER": "此帳號非指定擁有者",
    # 按鈕字樣
    "DRAFT_LABEL_LOGIN": "登入以讀取個人持股",
    "DRAFT_LABEL_LOGOUT": "登出",
    "DRAFT_LABEL_RELOAD": "重新讀取",
    # 原因類別
    "DRAFT_CATEGORY_DENIED": "授權被拒絕或已取消",
    "DRAFT_CATEGORY_SECURITY": "安全檢查未通過",
    "DRAFT_CATEGORY_PERMISSION": "沒有讀取權限",
    "DRAFT_CATEGORY_NOT_FOUND": "找不到指定的試算表或分頁",
    "DRAFT_CATEGORY_RATE_LIMIT": "請求過於頻繁，請稍後再試",
    "DRAFT_CATEGORY_NETWORK": "網路或上游服務異常",
    "DRAFT_CATEGORY_SCHEMA": "表頭與預期不符",
    "DRAFT_CATEGORY_OTHER": "讀取失敗",
    # 已授權態呈現
    "DRAFT_TEXT_CONNECTED_READONLY": "已連線（唯讀）",
    "DRAFT_TEXT_ROWS_DROPPED": "部分資料列格式不合，未顯示",
    # 持股列文字模板片段
    "DRAFT_TEXT_ROW_LOTS_OPEN": "（lots ",
    "DRAFT_TEXT_ROW_AVG_PRICE_SEP": "、avg_price ",
    "DRAFT_TEXT_ROW_CLOSE": "）",
    "DRAFT_TEXT_ROW_JOIN": "；",
    # R7-ES-S1 追加（GPT c7479834491 Q3／Q6 已核原句；客戶 c7498997731 核准更新本守衛 19→21）
    "DRAFT_TEXT_ALL_ROWS_INVALID": "已讀到{n}列資料，但全部格式不符，未顯示（不代表沒有持股）",
    "DRAFT_TEXT_NO_DISPLAYABLE_ROWS": "目前未讀到可顯示的持股資料",
}


def _live_draft_constants() -> dict[str, str]:
    return {k: v for k, v in vars(H).items()
            if k.startswith("DRAFT_") and isinstance(v, str)}


def test_approved_table_itself_has_21_items():
    """表本身的健全性：21 項、名稱唯一（dict 保證）、值皆為非空字串。"""
    assert len(APPROVED_COPY) == 21
    assert all(isinstance(v, str) and v for v in APPROVED_COPY.values())


def test_draft_texts_count_is_21():
    assert len(H.DRAFT_TEXTS) == 21


def test_constant_name_set_is_exactly_the_approved_set():
    """無新增、無缺漏、無改名：`DRAFT_*` 字串常數的名稱集合必須等於核准集合。"""
    live = _live_draft_constants()
    assert set(live) == set(APPROVED_COPY), (
        f"新增={sorted(set(live) - set(APPROVED_COPY))} 缺漏={sorted(set(APPROVED_COPY) - set(live))}")


@pytest.mark.parametrize("name,expected", sorted(APPROVED_COPY.items()))
def test_each_copy_constant_is_byte_identical_to_the_approved_value(name, expected):
    """逐項（常數名 → 字面值）相等；⛔ 不是只比集合。"""
    assert hasattr(H, name), f"缺少常數 {name}"
    assert getattr(H, name) == expected


def test_live_dict_equals_approved_dict():
    """整體字典相等（任一項改字、增、刪都會在此與上面逐項測試同時出現差異）。"""
    assert _live_draft_constants() == APPROVED_COPY


def test_draft_texts_tuple_is_the_approved_values_in_declared_order():
    """`DRAFT_TEXTS` 是 PR／審核待審清單的來源：內容與順序皆須等於核准表（順序＝宣告順序）。"""
    assert H.DRAFT_TEXTS == tuple(APPROVED_COPY.values())
    assert len(set(H.DRAFT_TEXTS)) == len(H.DRAFT_TEXTS), "DRAFT_TEXTS 不得有重複字樣"


def test_every_constant_is_listed_in_draft_texts_exactly_once():
    """名稱→值對映與 `DRAFT_TEXTS` 互相涵蓋：沒有常數漏列、也沒有字串只在 tuple 裡而沒有名稱。"""
    live_values = sorted(_live_draft_constants().values())
    assert live_values == sorted(H.DRAFT_TEXTS)


def test_category_mapping_still_uses_only_approved_copy():
    """原因碼 → 類別字樣的對映輸出必須都落在核准字樣內（防止有人在 `_CATEGORY_BY_REASON` 內塞字面值）。"""
    approved_values = set(APPROVED_COPY.values())
    assert set(H._CATEGORY_BY_REASON.values()) <= approved_values
    assert H.category_text_for_reason(None) == APPROVED_COPY["DRAFT_CATEGORY_OTHER"]
    assert H.category_text_for_reason("__unknown__") == APPROVED_COPY["DRAFT_CATEGORY_OTHER"]


# ── 牙齒：確認「改一個字／刪一項／新增一項」比對邏輯真的會紅 ─────────────────────────
def _diff(live: dict[str, str]) -> bool:
    return live != APPROVED_COPY


def test_comparison_has_teeth_against_in_memory_mutations():
    live = _live_draft_constants()
    assert not _diff(live)
    changed = dict(live, DRAFT_LABEL_LOGOUT="登出。")
    assert _diff(changed)
    removed = {k: v for k, v in live.items() if k != "DRAFT_TEXT_ROW_JOIN"}
    assert _diff(removed)
    added = dict(live, DRAFT_TEXT_EXTRA="新增字樣")
    assert _diff(added)
    swapped = dict(live, DRAFT_LABEL_LOGIN=live["DRAFT_LABEL_RELOAD"], DRAFT_LABEL_RELOAD=live["DRAFT_LABEL_LOGIN"])
    assert _diff(swapped)
