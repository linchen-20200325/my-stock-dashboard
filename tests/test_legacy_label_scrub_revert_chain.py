"""test_legacy_label_scrub_revert_chain.py — legacy label scrub（A-6 補強：main 既有 5 年現金流舊本體例外 label 過 scrub_secrets；純安全守衛、內部 label 文字，旗標關行為不變）的還原鏈新頭節

本批改動之檔被舊鏈（A-6／C17 接入批 #1679 …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain.a6_revert_for` 之前（最新頭節：legacy_label_scrub → c17 → sink → A-6 本體）：`legacy_label_scrub_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ main 4bc2e52e（含 #1686）（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
LEGACY_LABEL_SCRUB_BASE_SHA = {'src/data/stock/tw_stock_data_fetcher.py': 'e14a001bb7a34202630f093c1035f0dac5485e4be096b88c83bc8e4c77f6ff1b'}
LEGACY_LABEL_SCRUB_REVERT_PAIRS = {'src/data/stock/tw_stock_data_fetcher.py': (('        raise _CachedFailure({**_empty, "label": '
                                              'f"例外:{type(_e).__name__}:{scrub_secrets(str(_e))}"})\n',
                                              '        raise _CachedFailure({**_empty, "label": '
                                              'f"例外:{type(_e).__name__}:{_e}"})\n'),)}


def legacy_label_scrub_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = LEGACY_LABEL_SCRUB_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} LEGACY_LABEL_SCRUB 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_legacy_label_scrub_revert_is_exact_base_source():
    assert set(LEGACY_LABEL_SCRUB_REVERT_PAIRS) == set(LEGACY_LABEL_SCRUB_BASE_SHA)
    for rel in sorted(LEGACY_LABEL_SCRUB_REVERT_PAIRS):
        code = legacy_label_scrub_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == LEGACY_LABEL_SCRUB_BASE_SHA[rel], rel
        assert legacy_label_scrub_revert_for(rel, code) == code, rel


def test_legacy_label_scrub_anchors_present_once_and_never_in_base():
    for rel, pairs in LEGACY_LABEL_SCRUB_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = legacy_label_scrub_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_legacy_label_scrub_revert_ignores_other_files():
    assert legacy_label_scrub_revert_for("src/services/other.py", "x") == "x"


def test_a6_entry_applies_legacy_label_scrub_node_first():
    """鏈序鎖：c17 → nas_tls → legacy_label_scrub → sink → A-6 本體（兩節不同檔，互不干涉；皆先於 sink／A-6）。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    a = " ".join(inspect.getsource(a6_revert_for).split())
    assert "c17_wiring_revert_for( file_path, nas_tls_revert_for(file_path, legacy_label_scrub_revert_for(file_path, code)))" in a
