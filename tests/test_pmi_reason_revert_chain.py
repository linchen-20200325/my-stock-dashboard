"""tests/test_pmi_reason_revert_chain.py — M08 利差標籤／原因（GPT 定稿）＋PMI 卡 reason 改用既有「此項目尚未開放」（#1689；Q40／GPT：0 個新字串、不接線）的還原鏈新頭節。

`src/services/ui2/real_canonical.py` 已被舊鏈（含 `tests/test_release_axis_revert_chain.py`）鎖定為「還原後等於基底」；本批只改
利差、PMI 兩行的字樣 ⇒ 在 A-6 還原入口（`tests/test_a6_revert_chain.py::a6_revert_for`）**最前面再接一節** `pmi_reason_revert_for`
（⛔ 不動任何舊表／舊基底 sha、不放寬斷言、不 skip、不刪測試）。本節基底 ＝ 本節還原後的檔案（即尚未改 PMI reason 的版本）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FILE = 'src/services/ui2/real_canonical.py'
PMI_REASON_BASE_SHA = '390fc12acc99440737c90fcedc2a3712591a98e054ba1b4d00916b42ea168c0c'
PMI_REASON_REVERT_PAIRS = (('_not_provided("pmi", "PMI／景氣", _R_SESSION),',
                            '_not_provided("pmi", "PMI／景氣", "台灣 PMI 與景氣燈號意義不同，用哪一個尚待定義"),'),
                           ('            _not_provided("spread", "利差（美債 10Y−2Y）", "資料來源、日期與使用授權尚未確認，暫不提供"),    # GPT 定稿 M08（c7581270667）：現行可見字更正，無旗標',
                            '            _not_provided("spread", "利差", "「利差」尚無正式定義（10Y-2Y／10Y-3M／M1B-M2 擇一，待定義）"),'),)


def pmi_reason_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本表檔案或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != FILE:
        return code
    counts = [code.count(new) for new, _old in PMI_REASON_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} PMI reason 還原組錨點漂移（出現次數 {counts}；應全 1 或全 0）—— 須重產還原組"
    for new, old in PMI_REASON_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_pmi_reason_revert_is_exact_pre_batch_source():
    code = pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8"))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == PMI_REASON_BASE_SHA


def test_pmi_reason_revert_is_idempotent_and_ignores_other_files():
    once = pmi_reason_revert_for(FILE, (REPO / FILE).read_text(encoding="utf-8"))
    assert pmi_reason_revert_for(FILE, once) == once
    assert pmi_reason_revert_for("src/services/ui2/real_feed.py", "x = 1\n") == "x = 1\n"


def test_pmi_reason_anchor_present_once_in_current_file_and_never_in_reverted():
    cur = (REPO / FILE).read_text(encoding="utf-8")
    assert all(cur.count(new) == 1 for new, _ in PMI_REASON_REVERT_PAIRS)
    assert all(pmi_reason_revert_for(FILE, cur).count(new) == 0 for new, _ in PMI_REASON_REVERT_PAIRS)
