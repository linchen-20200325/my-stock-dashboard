"""DH-C2A2-PAYLOAD-SURROGATE（2026-12-10，有意識的接鏈，⛔ 不是漏改）—— `risk_cap_apply.py` 的還原鏈節。

本 repo 慣例（見 `tests/test_dec074_revert_chain.py`）：每批改到被舊批次 sha 守衛管的檔，就在鏈頭接一節，
把本批改動換回基底（`origin/main`，本批開工前）的寫法，舊批次守衛才仍比對各自的基底 sha256。
本批改動：寫檔前預檢 `json.dumps(payload, …)` 後面加 `.encode("utf-8")`（只改失敗時點；成功語意不變）。

還原組由 `difflib` 對 `git show <基底>:<檔>` 與工作樹逐 hunk 產生；只套一次（idempotent）。基底 sha 寫死以免測試依賴 git。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

DH_C2A2_SURR_BASE_SHA = {'src/services/risk_cap_apply.py': '18ec4f6f45dfb4525a58349b58afe28e2f4ac853a9695fa02e28e7ae52cefcda'}

#: (修後逐字, 修前逐字)；每組在現行檔恰一處。
DH_C2A2_SURR_REVERT_PAIRS = {'src/services/risk_cap_apply.py': [('    # 📌 DH-C2A2-PAYLOAD-SURROGATE：與 `_write_state_lock` 落檔同一條編碼路徑（utf-8）自驗 —— lone surrogate（例 "\\ud800"）\n'
                                     '    #   要到 utf-8 encode 才炸；改成先 `.encode("utf-8")` ⇒ 失敗點提前到「尚未開任何檔」之前。**只改失敗時點**：\n'
                                     '    #   同一個例外型別（UnicodeEncodeError）、同樣整輪失敗往上拋、兩個檔都不動；能成功寫檔的 payload 一定 encode 得過 ⇒ 成功語意不變。\n'
                                     '    json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")\n',
                                     '    json.dumps(payload, ensure_ascii=False, allow_nan=False)\n')]}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def dh_c2a2_surrogate_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回本批（DH-C2A2-PAYLOAD-SURROGATE）之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    pairs = DH_C2A2_SURR_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code            # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_dh_c2a2_surrogate_revert_is_exact_base_source():
    for rel in sorted(DH_C2A2_SURR_REVERT_PAIRS):
        code = dh_c2a2_surrogate_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == DH_C2A2_SURR_BASE_SHA[rel], rel


def test_dh_c2a2_surrogate_revert_is_idempotent():
    for rel in sorted(DH_C2A2_SURR_REVERT_PAIRS):
        once = dh_c2a2_surrogate_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert dh_c2a2_surrogate_revert_for(rel, once) == once, rel
