"""P3 唯讀持股 —— B2 守衛（`test_v2_silent_fail_b10_sheet.py::TestExistingCallersUnchanged::test_c_no_other_caller_passes_the_new_param`）的負控（牙齒）。

背景：#1315（STK-1315-TALLY，AI2 依 c7416316255 裁定）只**精確**在 B2 允許集合加 `src/data/portfolio/sheet_readonly_client.py`
（P3 唯讀持股只為保留缺值列、R2）。本檔證明這個放行**只開了那一個縫**：第 5 個傳 `keep_blank` 的檔仍會讓 B2 變紅。

做法（取捨）：⛔ 不複製 B2 的掃描邏輯（複製會變成「測自己的副本」，B2 被放寬時本檔仍綠）。
改成**直接執行 B2 的那個測試方法本身**，只把它的 `_REPO` 指到一個合成的假 repo（tmp）——假 repo 只含幾個 `.py` 小檔，
每檔一個 `f(keep_blank=True)` 呼叫。所以 B2 的掃描範圍／比對方式若被放寬，這裡的「第 5 個檔」案例就會變綠而使本檔紅燈。
零網路、零真實資料。結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import pathlib

import pytest

import tests.test_v2_silent_fail_b10_sheet as B2

#: B2 目前允許的四個檔（與 B2 內的集合逐字相同；若 B2 改動，本檔的基準案例會紅，提醒同步檢視）。
ALLOWED = (
    "src/data/portfolio/gsheet_portfolio.py",
    "src/data/portfolio/sheet_readonly_client.py",
    "src/services/holdings_service.py",
    "src/ui/views/page_hold.py",
)
_CALL = "def f(x):\n    return g(x, keep_blank=True)\n"


def _fake_repo(root: pathlib.Path, files) -> pathlib.Path:
    for rel in files:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_CALL, encoding="utf-8")
    return root


def _run_b2(monkeypatch, root: pathlib.Path) -> None:
    monkeypatch.setattr(B2, "_REPO", root)
    B2.TestExistingCallersUnchanged().test_c_no_other_caller_passes_the_new_param()


def test_baseline_exactly_the_four_allowed_files_pass_b2(tmp_path, monkeypatch):
    """基準：只有四個允許的檔 → B2 綠（證明下面的紅燈只來自「多的那一個檔」，不是假 repo 本身壞掉）。"""
    _run_b2(monkeypatch, _fake_repo(tmp_path, ALLOWED))


@pytest.mark.parametrize("extra", [
    "src/data/portfolio/sheet_other.py",            # 同名族 `sheet_*.py`：不得因為長得像 sheet_readonly_client 就放行
    "src/data/portfolio/sheet_readonly_client2.py",
    "src/services/ui2_holdings_readonly_service.py",  # P3 的 L3 也不准直接傳 keep_blank（只有 L1 那一檔被授權）
    "src/ui/tabs/tab_something.py",
    "scripts/some_cron.py",
    "app.py",
])
def test_a_fifth_file_passing_keep_blank_still_turns_b2_red(tmp_path, monkeypatch, extra):
    root = _fake_repo(tmp_path, (*ALLOWED, extra))
    with pytest.raises(AssertionError):
        _run_b2(monkeypatch, root)


def test_removing_one_allowed_file_also_turns_b2_red(tmp_path, monkeypatch):
    """集合是『等於』不是『包含』：少一個也紅（防有人把比對改成 `<=`／子集而放寬）。"""
    with pytest.raises(AssertionError):
        _run_b2(monkeypatch, _fake_repo(tmp_path, ALLOWED[:1] + ALLOWED[2:]))


def test_the_p3_client_really_is_the_one_new_caller_in_the_real_repo():
    """真 repo：`sheet_readonly_client.py` 確實有 `keep_blank=` 呼叫（B2 允許它不是空白支票），且它是唯一的 P3 檔。"""
    import ast
    repo = pathlib.Path(B2.__file__).resolve().parents[1]
    p3_hits = []
    for rel in ("src/data/portfolio/sheet_readonly_client.py", "src/services/ui2_holdings_readonly_service.py"):
        tree = ast.parse((repo / rel).read_text(encoding="utf-8"))
        if any(isinstance(n, ast.keyword) and n.arg == "keep_blank" for n in ast.walk(tree)):
            p3_hits.append(rel)
    assert p3_hits == ["src/data/portfolio/sheet_readonly_client.py"]
