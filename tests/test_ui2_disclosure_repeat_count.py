"""R7 R2 兄弟量測工具 `disclosure_repeat_count` 的純函式單元＋負控（不起瀏覽器；量測本身不判通過／失敗）。"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.ui2_viewport import disclosure_repeat_count as D
from tests.ui2_viewport import measure_viewport as MV

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tests" / "ui2_viewport" / "disclosure_repeat_count.py"


def test_counts_asof_repeats_exactly():
    lines = ["標題", "⬜ 資料日未提供", "A", "⬜ 資料日未提供", "⬜ 資料日未提供", "B"]
    r = D.count_repeats(lines)
    assert r["asof"] == {"⬜ 資料日未提供": 3} and r["asof_redundant"] == 2 and r["other_redundant"] == 0 and r["total_lines"] == 6


def test_other_repeats_are_separate_from_asof():
    r = D.count_repeats(["⬜ 尚未提供", "x", "⬜ 尚未提供", "資料時點：來源未提供", "資料時點：來源未提供"])
    assert r["other"] == {"⬜ 尚未提供": 2} and r["asof"] == {"資料時點：來源未提供": 2}
    assert (r["asof_redundant"], r["other_redundant"]) == (1, 1)


def test_mutation_duplicating_one_asof_sentence_raises_count_by_one():
    """負控：多複製一句 as-of 揭露 → asof_redundant 恰 +1（量測抓得到重複，不是恆 0）。"""
    base = ["a", "資料日：2026-12-09", "b", "資料日：2026-12-09"]
    r0 = D.count_repeats(base)
    r1 = D.count_repeats(base + ["資料日：2026-12-09"])
    assert r1["asof_redundant"] == r0["asof_redundant"] + 1


def test_unique_lines_yield_zero_and_empty_input_is_safe():
    assert D.count_repeats(["a", "資料日：1", "資料日：2"])["asof_redundant"] == 0
    r = D.count_repeats([])
    assert r["total_lines"] == 0 and r["asof_redundant"] == 0 and r["other_redundant"] == 0


def test_visible_lines_drops_blank_and_icon_ligatures_and_strips():
    assert D.visible_lines("  a  \n\n keyboard_arrow_right \nb\n   \n") == ["a", "b"]


@pytest.mark.parametrize("bad", [None, 3, b"x", ["a"]])
def test_visible_lines_rejects_non_str(bad):
    with pytest.raises(TypeError):
        D.visible_lines(bad)  # type: ignore[arg-type]


def test_tool_is_sibling_outside_source_hash_scope():
    """量測工具不得落入 DEC-137 source_hash 範圍（否則會逼重生既有證據）。"""
    rel = TOOL.relative_to(ROOT).as_posix()
    assert rel not in {Path(p).relative_to(ROOT).as_posix() if Path(p).is_absolute() else str(p) for p in MV.source_files(ROOT)}


def test_tool_has_no_pass_threshold_and_writes_nothing():
    """只量不判：原始碼不得出現檔案寫入或 assert／門檻判定（不新增判準）。"""
    tree = ast.parse(TOOL.read_text(encoding="utf-8"))
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not ({"write_text", "write_bytes", "open"} & names)
    assert not any(isinstance(n, ast.Assert) for n in ast.walk(tree))


@pytest.mark.ui2_browser
def test_full_path_negative_control_in_real_browser():
    """整條路徑負控（真瀏覽器）：容器層可見重複一句 → +1；隱藏重複句 → 不計。
    ui2_browser 標記：一般 pytest 不跑；CI `ui2-browser` lane（UI2_BROWSER_LANE=required）缺瀏覽器＝紅，不得 skip＝PASS。"""
    import sys
    from tests.ui2_browser import require_browser

    require_browser()          # 缺 playwright：required lane → fail；本機 → skip（唯一許可處）
    try:
        out = D.selftest(sys.executable)
    except RuntimeError as e:
        if "整條路徑負控失敗" in str(e) or "找不到內容容器" in str(e):
            raise
        require_browser(f"無可用瀏覽器環境：{e}")
    assert out["after_visible_dup"] == out["base"] + 1 and out["after_hidden_dup"] == out["base"]
