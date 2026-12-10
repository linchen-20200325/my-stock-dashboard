"""tests/test_txo_fill0_revert_chain.py — W-DH-LI-OI-TXO-FILL0（TXO 無外資列 ⇒ 外(選) 缺值，DEC-038 缺值不填 0）的還原鏈新頭節。

本批在 `src/data/macro/leading_indicators.py` 的 TXO 彙總段新增 `extN` 外資列計數，並讓「該日無外資列」不寫入 `opt_dict`。
該檔被舊鏈（DH-LI-OI-COERCE `oi_coerce_revert_for` → C1 …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；
本批改動落在其比對範圍之內 ⇒ 在鏈頭**往前再接一節**：`oi_coerce_revert_for` 開頭先呼叫本節 `txo_fill0_revert_for`
（比照 MM／TWII 接鏈作法；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `ce403e34`（可重跑：`git show ce403e34:src/data/macro/leading_indicators.py | sha256sum`）。
測試不依賴 git（sha 與還原組皆寫死）。還原組由 difflib 產生並於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_REL = "src/data/macro/leading_indicators.py"
TXO_FILL0_BASE_SHA = "5de5694c651012f14a714efdef3600d36549b47ba597b0dba2436d7dab31918d"
TXO_FILL0_REVERT_PAIRS = (('            if dk not in agg:\n'
  '                agg[dk] = dict(callV=0, putV=0, extBC=0.0, extSC=0.0, extBP=0.0, extSP=0.0, extNC=0, '
  'extNP=0)\n'
  '            b   = agg[dk]\n',
  '            if dk not in agg:\n'
  '                agg[dk] = dict(callV=0, putV=0, extBC=0.0, extSC=0.0, extBP=0.0, extSP=0.0)\n'
  '            b   = agg[dk]\n'),
 ('            ext = ("外資" in ii) and ("自營" not in ii)\n'
  '            if ext and "買權" in cp:\n'
  '                b["extNC"] += 1   # DH-LI-OI-TXO-FILL0：該日外資買權／賣權列數（缺任一邊＝缺值，不是以 0 計入淨額）\n'
  '            elif ext and "賣權" in cp:\n'
  '                b["extNP"] += 1\n'
  '            if "買權" in cp or "賣權" in cp:\n',
  '            ext = ("外資" in ii) and ("自營" not in ii)\n            if "買權" in cp or "賣權" in cp:\n'),
 ('                pcr_src[dk] = PCR_SRC_FINMIND_EST\n'
  '            # DH-LI-OI-TXO-FILL0（DEC-038 缺值不填 0）：該日完全沒有外資 TXO 列 ⇒ 外(選) 缺值（不入 opt_dict），\n'
  '            #   與期貨段「無外資列＝缺值」一致；**買權與賣權外資列須皆存在**（缺任一邊 ⇒ 缺值，不以 0 計入淨額）；\n'
  '            #   兩邊皆在且淨額真為 0 ⇒ 仍為 0。\n'
  '            if dk not in _opt_bad and b["extNC"] > 0 and b["extNP"] > 0:\n'
  '                opt_dict[dk] = round((b["extBC"] - b["extSC"] - b["extBP"] + b["extSP"]) / 10)\n',
  '                pcr_src[dk] = PCR_SRC_FINMIND_EST\n'
  '            if dk not in _opt_bad:\n'
  '                opt_dict[dk] = round((b["extBC"] - b["extSC"] - b["extBP"] + b["extSP"]) / 10)\n'))


def txo_fill0_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != _REL:
        return code
    counts = [code.count(new) for new, _old in TXO_FILL0_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} TXO-FILL0 還原組錨點漂移 {counts}"
    for new, old in TXO_FILL0_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_txo_fill0_revert_is_exact_base_source():
    code = txo_fill0_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == TXO_FILL0_BASE_SHA
    assert txo_fill0_revert_for(_REL, code) == code


def test_txo_fill0_anchors_present_once_and_never_in_base():
    cur = (REPO / _REL).read_text(encoding="utf-8")
    base = txo_fill0_revert_for(_REL, cur)
    for new, _old in TXO_FILL0_REVERT_PAIRS:
        assert cur.count(new) == 1 and base.count(new) == 0


def test_oi_coerce_head_calls_this_node_first():
    import inspect

    from tests.test_dh_li_oi_coerce import oi_coerce_revert_for
    s = inspect.getsource(oi_coerce_revert_for)
    assert s.index("txo_fill0_revert_for(") < s.index("OI_COERCE_REVERT_PAIRS")


def test_negative_control_wrong_pair_breaks_exact_base_sha(monkeypatch):
    """還原組故意寫錯 ⇒ 「還原體 ＝ 基底 sha」必紅（守衛有咬合力）。"""
    import tests.test_txo_fill0_revert_chain as me
    bad = tuple((n, o + "# 故意寫錯\n") if i == 0 else (n, o) for i, (n, o) in enumerate(me.TXO_FILL0_REVERT_PAIRS))
    monkeypatch.setattr(me, "TXO_FILL0_REVERT_PAIRS", bad)
    code = me.txo_fill0_revert_for(me._REL, (REPO / me._REL).read_text(encoding="utf-8"))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() != me.TXO_FILL0_BASE_SHA
