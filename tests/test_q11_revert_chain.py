"""tests/test_q11_revert_chain.py — Q11 重複代號（身分衝突偵測＋降級）的還原鏈新頭節。

本批改 `src/services/dividend_station_service.py::build_station_rows`（衝突列標 `KEY_INVALID_INPUTS`、市值／損益% 不算）。
該檔被舊鏈（`asof_only_revert` → … → 基底 sha256）以「新寫法 → 舊寫法」錨點還原；本批改動落在比對範圍之內 ⇒ 在鏈頭**再往前接一節**：
`asof_only_revert` 開頭先呼叫本節 `q11_revert_for`（比照 #1614 `station_vix_revert_for` 作法；⛔ 不動任何舊表與舊基底 sha、
不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `7da905eb`（可重跑：`git show 7da905eb:src/services/dividend_station_service.py | sha256sum`）。
測試不依賴 git（sha 與還原組皆寫死）。還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_REL = "src/services/dividend_station_service.py"
Q11_BASE_SHA = "c8ad77001ea97ad63937276285e3a5541e136619f28e37149a38637082c2dc3f"
Q11_REVERT_PAIRS = [('    rows: list[dict] = []\n'
  '    # Q11（GPT #1199）：**持有列**中同一檔（`T.normalize_ticker` 後相同，例 `2330`／`2330.TW`）出現 ≥2 列＝\n'
  '    # 身分衝突。只偵測、不去重、不加總、不挑列；衝突列下方標 `SS.KEY_INVALID_INPUTS=(張數, 均價)`\n'
  '    # （重用既有 Z49 機制與客戶句 `invalid_data_text`；受影響總額／配比／停利降級為 None，非衝突列原值保留）。\n'
  '    _dup_keys = T.ticker_conflict_keys(\n'
  '        str(_h.get("ticker", "") or "") for _h in (holdings or []) if bool(_h.get("held", True)))\n'
  '    for h in (holdings or []):\n',
  '    rows: list[dict] = []\n    for h in (holdings or []):\n'),
 ('                _cur = None if SS.ITEM_PRICE in _invalid else _cur\n'
  '            _is_dup = bool(held and _dup_keys and T.normalize_ticker(tk) in _dup_keys)\n'
  '            if _is_dup:\n'
  '                # Q11：同檔重複列 → 張數／均價歸屬不明（列值保留原樣，不回推、不合併）；與 Z49 異常項取聯集。\n'
  '                _conf = tuple(_i for _i in (SS.ITEM_LOTS, SS.ITEM_AVG_PRICE, SS.ITEM_PRICE)\n'
  '                              if _i in (SS.ITEM_LOTS, SS.ITEM_AVG_PRICE) or _i in _invalid)\n'
  '                print(f"[dividend_station] {tk} 同檔重複列（代號正規化後相同）→ 受影響總額不算（不去重、不加總）")\n'
  '                _row[SS.KEY_INVALID_INPUTS] = _conf\n'
  '            _row["市值"] = (float(_lots) * float(_cur)\n',
  '                _cur = None if SS.ITEM_PRICE in _invalid else _cur\n            _row["市值"] = (float(_lots) * float(_cur)\n'),
 ('            _row["現價"] = float(_cur) if _cur and float(_cur) > 0 else None\n'
  '            if _is_dup:\n'
  '                # Q11：張數歸屬不明 → 市值／損益% 不算（同 Z49「異常項不參與計算」；列上 張數／均價 原值保留，不回推）。\n'
  '                _row["市值"] = None\n'
  '                _row["損益%"] = None\n'
  '            # XV-ASOF：價格時間＋來源（非顯示鍵，加性；💼 ① E17 位置讀它）。過期價照樣計入上面兩個數字。\n',
  '            _row["現價"] = float(_cur) if _cur and float(_cur) > 0 else None\n'
  '            # XV-ASOF：價格時間＋來源（非顯示鍵，加性；💼 ① E17 位置讀它）。過期價照樣計入上面兩個數字。\n')]


def q11_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    if rel != _REL:
        return code
    counts = [code.count(new) for new, _old in Q11_REVERT_PAIRS]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} Q11 還原組錨點漂移 {counts}"
    for new, old in Q11_REVERT_PAIRS:
        code = code.replace(new, old)
    return code


def test_q11_revert_is_exact_base_source():
    # 📌 DH-MACRO-FETCH-BREAKER 較新、其後 Q6 P1（有意識的接鏈）：依序先換回 macro、再換回 P1，才是 Q11 當時的檔；斷言與基底 sha 一字未動。
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    from tests.test_station_vix_canonical_p1_revert_chain import vix_p1_revert_for
    code = q11_revert_for(_REL, vix_p1_revert_for(_REL, macro_breaker_revert_for(_REL, pmi_range_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8")))))
    assert hashlib.sha256(code.encode("utf-8")).hexdigest() == Q11_BASE_SHA
    assert q11_revert_for(_REL, code) == code


def test_q11_anchors_present_once_and_never_in_base():
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    from tests.test_station_vix_canonical_p1_revert_chain import vix_p1_revert_for
    cur = vix_p1_revert_for(_REL, macro_breaker_revert_for(_REL, pmi_range_revert_for(_REL, (REPO / _REL).read_text(encoding="utf-8"))))   # macro、P1 較新，依序先換回
    base = q11_revert_for(_REL, cur)
    for new, old in Q11_REVERT_PAIRS:
        assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1


def test_q11_revert_ignores_other_files():
    assert q11_revert_for("src/services/other.py", "x") == "x"


def test_chain_head_calls_q11_first():
    """`station_vix_revert_for`（#1614 節，`asof_only_revert` 的第一個呼叫）必須先呼叫本節。"""
    import inspect

    from tests.test_station_vix_revert_chain import station_vix_revert_for
    src = inspect.getsource(station_vix_revert_for)
    assert src.index("q11_revert_for(file_path, code)") < src.index("STATION_VIX_REVERT_PAIRS")
