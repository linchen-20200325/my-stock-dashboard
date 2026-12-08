"""UI_VISUAL_FIDELITY_GATE.md 專屬守衛（R18 全文取代後）：只留現行義務、無歷史層，Gate 條件／放行者／例外條件不得減。"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = "docs/governance/UI_VISUAL_FIDELITY_GATE.md"

# 歷史層標記：出現＝R18 違反
HISTORY_MARKERS = ("原 §-", "§-1", "§-2", "📌", "SUPERSEDED", "HISTORICAL", "~~", "append-only", "有意識的更新", "就地加註")

# 現行義務：（說明, 必含字串）
OBLIGATIONS = (
    ("A1～A11 全在", tuple(f"| A{i} |" for i in range(1, 12))),
    ("V1～V11 全在", tuple(f"| V{i} |" for i in range(1, 12))),
    ("合計規則", ("A 或 V 任一 ❌ ＝ Gate **不通過**", "🟡 合計 ≥ 4 項亦視為 ❌")),
    ("判定者與放行", ("獨立 QA 組判 Gate", "AI 總管複驗", "不得標 complete")),
    ("截圖規格", ("1440×900", "390×844", "冷啟動", "已載入")),
    ("例外流程四列", ("真資料／Streamlit／mobile 限制", "後續客戶裁示覆蓋 blueprint", "版面設計變更", "技術上做不到")),
    ("資料規則不被 Gate 勝過", ("不勝過資料規則", "不豁免任何資料／投資／安全守衛")),
    ("三層 / 缺值 / 手機 hover", ("第一眼／第二眼／第三層", "⬜ chip／placeholder", "`title=`")),
    ("DEC-122 兩項檢查", ("Decision Density", "Text Reduction")),
    ("現行例外四筆", ("DEC-117 Q7", "DEC-119", "DEC-120", "成立條件")),
    ("DEC-119 條件①～⑤", tuple(c for c in "①②③④⑤")),
    ("例外只限市場頁", ("⛔ 不得泛化他頁", "只限 📊 市場頁")),
    ("工具邊界", ("工具不得被 `app.py`、`src/**`、`shared/**`、`tests/**` import",)),
    ("A8 New UI2／Legacy 句", ("New UI2：下沉清單內容不在外露層（≥ 32 字非客戶原句為 0），且仍存在於 backend Evidence／🗂 資料的完整健康", "Legacy（凍結）：下沉清單（契約 §5）全在 L3")),
    ("V11 New UI2／Legacy 句", ("New UI2：資料健康度各層在手機可點開，四個投資頁不另設 L3 內容", "Legacy（凍結）：所有 L3 內容在手機可點開")),
    ("全綠不等於完成", ("全綠 ≠ UI Stage complete",)),
    ("市場頁手機首屏現行規則指標", ("FINAL_UI_CONTRACT_FREEZE_2026-11-02.md` §0.1.6／§16.1-M",)),
    ("市場頁手機⚡首屏", ("須在 390×844 第一屏",)),
    ("DEC-119 A5 不計 ❌", ("A5 不計為 ❌",)),
    ("DEC-120 不升格", ("不因 §2「🟡 ≥4 視為 ❌」升格",)),
    ("A8／V11 New UI2 讀法", ("backend Evidence／🗂 資料的完整健康", "四個投資頁不另設 L3 內容")),
    ("👤 我的不重做 L2／L3", ("👤 我的頁不要求重做 L2／L3",)),
    ("未結案／不得寫 complete", ("BACKLOG 不得把該 Stage 移到「已結案」", "HANDOFF 不得寫 complete")),
    ("New UI2 三層讀法", ("第一眼／第二眼在頁內", "完整 evidence 層")),
)


def _text() -> str:
    return (ROOT / GATE).read_text(encoding="utf-8")


def history_violations(t: str) -> list[str]:
    return [m for m in HISTORY_MARKERS if m in t]


# 已被客戶 DEC-128 取代的 Legacy 讀法：只准以「Legacy（凍結）：」前綴出現
SUPERSEDED_READINGS = ("所有 L3 內容在手機可點開", "下沉清單（契約 §5）全在 L3")
LEGACY_PREFIX = "Legacy（凍結）："
CORE_RULE = "全綠 ≠ UI Stage complete"


def superseded_reading_violations(t: str) -> list[str]:
    out = []
    for ph in SUPERSEDED_READINGS:
        for m in re.finditer(re.escape(ph), t):
            if t[max(0, m.start() - len(LEGACY_PREFIX)):m.start()] != LEGACY_PREFIX:
                out.append(ph)
    return out


def core_rule_count_violation(t: str) -> list[str]:
    return [] if t.count(CORE_RULE) == 1 else [f"count={t.count(CORE_RULE)}"]


def missing_obligations(t: str) -> list[str]:
    out = []
    for name, needles in OBLIGATIONS:
        for n in needles:
            if n not in t:
                out.append(f"{name}:{n}")
    return out


def broken_pointers(t: str, rules: str) -> list[str]:
    bad = []
    for m in re.finditer(r"PROJECT_RULES\.md`? 第 (\d+) 節 (\d+\.\d+)", t):
        if re.search(rf"^### {re.escape(m.group(2))}\b", rules, re.M) is None:
            bad.append(m.group(2))
    return bad


def _rules() -> str:
    return (ROOT / "PROJECT_RULES.md").read_text(encoding="utf-8")


def test_gate_has_no_history_layer():
    assert history_violations(_text()) == []


def test_gate_keeps_all_current_obligations():
    assert missing_obligations(_text()) == []


def test_gate_pointers_into_project_rules_resolve():
    assert broken_pointers(_text(), _rules()) == []


def test_gate_section_numbers_stay_stable():
    t = _text()
    for h in ("## §1 ", "## §2 ", "## §3 ", "## §4 ", "## §5 ", "## §6 ", "## §7 ", "## §8 "):
        assert h in t, h


# ---- 負控：守衛本身必須抓得到違規 ----
@pytest.mark.parametrize("marker", HISTORY_MARKERS)
def test_negative_history_marker_detected(marker):
    assert marker in history_violations(_text() + "\n" + marker)


@pytest.mark.parametrize("name,needles", OBLIGATIONS)
def test_negative_each_obligation_detected_when_removed(name, needles):
    t = _text()
    for n in needles:
        mutated = t.replace(n, "")
        assert any(x.startswith(name + ":") for x in missing_obligations(mutated)), (name, n)


def test_negative_broken_pointer_detected():
    t = _text().replace("第 38 節 38.5", "第 38 節 38.99", 1)
    assert broken_pointers(t, _rules()) == ["38.99"]


def test_no_superseded_l3_reading_outside_legacy():
    assert superseded_reading_violations(_text()) == []


def test_core_rule_has_single_authority_in_gate_doc():
    assert core_rule_count_violation(_text()) == []


@pytest.mark.parametrize("ph", SUPERSEDED_READINGS)
def test_negative_superseded_reading_detected(ph):
    t = _text()
    assert superseded_reading_violations(t.replace(LEGACY_PREFIX + ph, ph)) == [ph]
    assert superseded_reading_violations(t + "\n" + ph) == [ph]


def test_negative_core_rule_duplicate_or_missing_detected():
    t = _text()
    assert core_rule_count_violation(t + "\n" + CORE_RULE) != []
    assert core_rule_count_violation(t.replace(CORE_RULE, "")) != []
