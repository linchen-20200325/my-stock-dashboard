"""STK-R6-INTEG：docs/vnext R6 取代式整併層守衛（只加不鬆；原文保留、R6 為目標層不放行 Gate）。"""
from __future__ import annotations

from pathlib import Path

_V = Path(__file__).resolve().parent.parent / "docs" / "vnext"
_ACTIVE = "NEWUI2_ACTIVE_PRESENTATION_CONTRACT_2026-11-03.md"
_R6 = "c7454799931"


def _t(name: str) -> str:
    return (_V / name).read_text(encoding="utf-8")


def _sec13() -> str:
    t = _t(_ACTIVE)
    assert t.count("## §13 R6 取代式整併層") == 1
    return t.split("## §13 R6 取代式整併層", 1)[1]


def test_sec13_exists_with_markers():
    s = _sec13()
    for m in (_R6, "DEC-236", "目標層", "不放行", "未定"):
        assert m in s, m


def test_sec13_does_not_claim_release_or_implementation():
    s = _sec13()
    assert "已放行" not in s
    assert "已實作五頁" not in s


def test_active_contract_original_pins_preserved():
    t = _t(_ACTIVE)
    for h in ("### §2.5 桌機左側 Navigation Rail", "### 3.3 💼 持股", "### 3.4 👤 我的",
              "## §5 👤 我的 → 資料健康度", "### §5.1 Level 1 兩軸分離", "## §7 `🤖 OneBrain Outlook` 區塊"):
        assert t.count("\n" + h) == 1, h
        assert "R6" in t.split("\n" + h, 1)[1][:1200], h


def test_annotated_docs_carry_r6_marker_and_keep_original():
    marked = {
        "UI2_ONEBRAIN_FULL_PRODUCT_SPEC_V1_0_2026-11-23.md": "R6 對映",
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


def test_sec13_pins_core_claims():
    s = _sec13()
    for m in (
        "全站完整健康唯一集中於「資料與設定」",
        "不得因 UI 簡化、五頁整併、OneBrain 或去重而取消、分散完整診斷或降級",
        "設定／資料頁無投資 AI",
        "本檔仍是唯一的 Active presentation contract",
        "不宣稱既有 UI 已變更",
        "避免橫捲",
        "AI2 裁示",
    ):
        assert m in s, m
    assert not re.search(r"已(獲)?放行|放行了|已實作|宣稱(既有 )?UI 已(變更|實作)(?!.*不)", s.replace("不宣稱既有 UI 已變更", ""))
    assert "第二份 Active" not in s.replace("不並存第二份 Active", "")


def test_annotated_docs_note_itself_says_no_gate_release():
    for n in ("NEWUI2_MIGRATION_CUTOVER_CONTRACT_2026-11-02.md", "FINAL_UI_CONTRACT_FREEZE_2026-11-02.md",
              "NEWUI2_WIREFRAMES_2026-11-02.md", "NEWUI2_MOBILE_DRAWER_NAV_CONTRACT_2026-11-04.md"):
        t = _t(n)
        note = t.split("R6 錨點註記", 1)[1].split("\n", 1)[0]
        assert "不放行任何 Gate" in note and "不宣稱 UI 已變更" in note, n


def test_dec236_is_formally_cited_not_draft():
    for p in _V.glob("*.md"):
        assert "G1 起草中" not in p.read_text(encoding="utf-8"), p.name
    assert "DEC-236（已合併" in _t(_ACTIVE)
