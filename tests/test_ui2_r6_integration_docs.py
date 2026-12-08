"""STK-R6-INTEG：docs/vnext R6 取代式整併層守衛（只加不鬆；原文保留、R6 為目標層不放行 Gate）。"""
from __future__ import annotations

from pathlib import Path

_V = Path(__file__).resolve().parent.parent / "docs" / "vnext"
_ACTIVE = "NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md"
_R6 = "c7454799931"


def _t(name: str) -> str:
    return (_V / name).read_text(encoding="utf-8")


# R18 B 類：原 §13「R6 取代式整併層」已由 R7 單一權威與 AC 全文取代而移除；
# 以下改守現行 AC 全文的核心主張（A 類不變量不降），章節標題改為現行標題。
def _ac() -> str:
    return _t(_ACTIVE)


def test_ac_has_no_r6_history_layer_and_keeps_markers():
    t = _ac()
    assert "## §13 R6 取代式整併層" not in t
    for m in ("不放行任何 Gate", "不宣稱既有 UI 已變更", "未定"):
        assert m in t, m


def test_ac_does_not_claim_release_or_implementation():
    t = _ac()
    assert "已放行" not in t
    assert "已實作五頁" not in t


def test_active_contract_current_headings_preserved():
    t = _ac()
    for h in ("### §2.5 Account Area", "### 3.3 💼 持有", "### 3.4 👤 我的", "### 3.5 🗂 資料與設定",
              "## §5 🗂 資料與設定 → 資料健康度", "### §5.1 Level 1 兩軸分離", "## §7 `🤖 OneBrain Outlook` 區塊"):
        assert t.count("\n" + h) == 1, h


def test_annotated_docs_carry_r6_marker_and_keep_original():
    marked = {
        "UI2_ONEBRAIN_V1_0_ACTIVE_PRESENTATION_CONTRACT_DELTA_2026-11-24.md": "R6 讀法",
        "ONEBRAIN_GLOBAL_REVIEW_PLAIN_LANGUAGE_BLUEPRINT_2026-11-06.md": "R6 歷史標註",
        "PRESENTATION_CONTRACT_vNext_2026-10-29.md": "R6 位置取代註記",
        "NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md": "R6 錨點註記",
        "NEWUI2_AUDIT_ACCEPTANCE_CHECKLIST_2026-11-02.md": "R6 錨點註記",
        "NEWUI2_ARCHITECTURE_GATE_2026-11-02.md": "R6 錨點註記",
        "FINAL_UI_CONTRACT_FREEZE_2026-11-02.md": "R6 錨點註記",
        "NEWUI2_WIREFRAMES_2026-11-02.md": "R6 錨點註記",
        "NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md": "R6 錨點註記",
        "NEWUI2_UI_EXECUTION_SPEC_2026-11-04.md": "R6 錨點註記",
        "NEWUI2_TOP_FIVE_APPROVED_VISUAL_AND_SAFETY_GATE_2026-11-07.md": "R6 目標差額註記",
    }
    for n, m in marked.items():
        t = _t(n)
        assert m in t, n
        assert "不放行" in t or "未定" in t or "不宣稱" in t or "歷史" in t, n


# ── O-1359 M1：釘住三個核心宣稱（突變時轉紅）──────────────────────────────────
import re


def test_ac_pins_core_claims():
    s = _ac()
    for m in (
        "全站完整健康唯一集中於「資料與設定」",
        "不得因 UI 簡化、五頁整併、OneBrain 或去重而取消、分散完整診斷或降級",
        "設定／資料頁無投資 AI",
        "仍然只有這一套 Active SSOT，不並存第二份",
        "不宣稱既有 UI 已變更",
        "無橫向捲動",
        "AI2 裁示」者＝AI 總管裁示，**不是客戶逐字**",
        "DEC-236",
    ):
        assert m in s, m
    assert not re.search(r"已(獲)?放行|放行了|已實作|宣稱(既有 )?UI 已(變更|實作)(?!.*不)", s.replace("不宣稱既有 UI 已變更", ""))
    assert "第二份 Active" not in s.replace("不並存第二份", "")


def test_annotated_docs_note_itself_says_no_gate_release():
    for n in ("NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md", "FINAL_UI_CONTRACT_FREEZE_2026-11-02.md",
              "NEWUI2_WIREFRAMES_2026-11-02.md", "NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md"):
        t = _t(n)
        note = t.split("R6 錨點註記", 1)[1].split("\n", 1)[0]
        assert "不放行任何 Gate" in note and "不宣稱 UI 已變更" in note, n


def test_dec236_is_formally_cited_not_draft():
    for p in _V.glob("*.md"):
        assert "G1 起草中" not in p.read_text(encoding="utf-8"), p.name


# ── W-PROD-SPEC：V1.0 產品規格書改為現行全文後的專屬語意守衛（取代原 "R6 對映" 標記）──────────
_SPEC_V10 = "UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md"
_SPEC_V10_MUST = ("不放行任何 Gate", "不宣稱 UI 已變更", "NEWUI2_CURRENT_TARGET_R7",
                  "APPROVED PRODUCT SPECIFICATION", "未定")
_SPEC_V10_MUST_NOT = ("## R6 對映", "~~", "逐字存", "HANDOFF_HOT1")


def _spec_v10_violations(t: str) -> list[str]:
    bad = [f"缺：{m}" for m in _SPEC_V10_MUST if m not in t]
    bad += [f"不得含：{m}" for m in _SPEC_V10_MUST_NOT if m in t]
    return bad


def test_onebrain_full_spec_current_obligations():
    assert _spec_v10_violations(_t(_SPEC_V10)) == []


def test_onebrain_full_spec_guard_has_teeth_negative_controls():
    t = _t(_SPEC_V10)
    for m in _SPEC_V10_MUST:                       # 逐一移除必含句 → 必紅
        assert _spec_v10_violations(t.replace(m, "")), m
    for m in _SPEC_V10_MUST_NOT:                   # 逐一注入不得含字樣 → 必紅
        assert _spec_v10_violations(t + "\n" + m), m
