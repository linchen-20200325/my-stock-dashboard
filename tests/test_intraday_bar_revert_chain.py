"""tests/test_intraday_bar_revert_chain.py — DH-INTRADAY-BAR-VIX-BIAS-MA5（台股盤中進行中日 K 棒不入 BIAS240／MA5）的還原鏈新頭節。

本批改 `src/services/market_strategy.py`（get_market_assessment 入口）、`src/data/macro/macro_snapshot.py`（compute_twii_bias 的 `bar_filter`）、
`src/services/macro_trio_orchestrator.py`（注入 L2 純函式）。這三檔被舊鏈（c1／dec074→z62→z35／z36、i1208pr2、mm…）以「新寫法 → 舊寫法」錨點
還原成基底 sha256；本批改動落在比對範圍之內 ⇒ 在**各條鏈的鏈頭**往前接一節：`c1_revert_for`／`i1208pr2_revert_for`／`mm_revert_for`
開頭先呼叫本節 `intraday_revert_for`（比照 #1614 `station_vix_revert_for` 作法；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。
有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `4585c313`（可重跑：`git show 4585c313:<檔> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
INTRADAY_BASE_SHA = {'src/services/market_strategy.py': '8b5bd5f180743af24f36ddf950a7e64762ef0220ecc219f8665525af549d61b0', 'src/data/macro/macro_snapshot.py': '447df3f2a85d2e1e5db46d47f2fde614138e27309a32e1d07b451b2304379020', 'src/services/macro_trio_orchestrator.py': '21f820016c50c5b473ad51537e410c1953bb1a481e3eb56488ec9e4d75c57b66'}
INTRADAY_REVERT_PAIRS = {'src/data/macro/macro_snapshot.py': [('\n'
                                       'def compute_twii_bias(twii_local, *, bar_filter=None) -> dict | None:\n'
                                       '    """從 TWII 日線 df 算 MA20/60/120/240 + bias_*。\n',
                                       '\n'
                                       'def compute_twii_bias(twii_local) -> dict | None:\n'
                                       '    """從 TWII 日線 df 算 MA20/60/120/240 + bias_*。\n'),
                                      ('    """\n'
                                       '    # DH-INTRADAY-BAR-VIX-BIAS-MA5：`bar_filter`（L3 注入的 L2 純函式 `drop_in_progress_tw_bar`；L1 不 '
                                       'import L2）套在\n'
                                       '    #   「實際用來算的那份」frame（本地或 2 年 fallback）。None＝與修前逐位相同。\n'
                                       '    _twii = bar_filter(twii_local) if bar_filter is not None else twii_local\n'
                                       "    _cc_b = 'Close' if (_twii is not None and 'Close' in getattr(_twii, 'columns', [])) else "
                                       "'close'\n",
                                       '    """\n'
                                       '    _twii = twii_local\n'
                                       "    _cc_b = 'Close' if (_twii is not None and 'Close' in getattr(_twii, 'columns', [])) else "
                                       "'close'\n"),
                                      ('            _twii_2y = fetch_twii_2y_for_ma240()\n'
                                       '            if _twii_2y is not None and bar_filter is not None:\n'
                                       '                _twii_2y = bar_filter(_twii_2y)\n'
                                       '            if _twii_2y is not None and len(_twii_2y) >= 240:\n',
                                       '            _twii_2y = fetch_twii_2y_for_ma240()\n'
                                       '            if _twii_2y is not None and len(_twii_2y) >= 240:\n')],
 'src/services/macro_trio_orchestrator.py': [('        try:\n'
                                              '            from src.compute.macro.intraday_bar import drop_in_progress_tw_bar\n'
                                              '            from src.data.macro.macro_snapshot import compute_twii_bias\n',
                                              '        try:\n            from src.data.macro.macro_snapshot import compute_twii_bias\n'),
                                             ('            from src.data.macro.macro_snapshot import compute_twii_bias\n'
                                              '            # DH-INTRADAY-BAR-VIX-BIAS-MA5：盤中進行中棒不入 BIAS240（L3 注入 L2 純函式；L1 本身不 import '
                                              'L2）。\n'
                                              "            return compute_twii_bias(tw_raw.get('台股加權指數'), "
                                              'bar_filter=drop_in_progress_tw_bar)\n'
                                              '        except Exception as _bias_e:\n',
                                              '            from src.data.macro.macro_snapshot import compute_twii_bias\n'
                                              "            return compute_twii_bias(tw_raw.get('台股加權指數'))\n"
                                              '        except Exception as _bias_e:\n')],
 'src/services/market_strategy.py': [('\n'
                                      '    # DH-INTRADAY-BAR-VIX-BIAS-MA5：台股盤中（13:30 '
                                      '前）的「今天」進行中棒不當收盤算入（MA5／MA60／MA120／index_below_ma5／index_as_of\n'
                                      '    # 皆以上一完整交易日為準）。主路徑與備援自抓同一入口；收盤後／非交易日原物不動。\n'
                                      '    from src.compute.macro.intraday_bar import drop_in_progress_tw_bar\n'
                                      '    df_index = drop_in_progress_tw_bar(df_index)\n'
                                      '\n'
                                      '    if df_index is None or df_index.empty:\n',
                                      '\n    if df_index is None or df_index.empty:\n')]}


def intraday_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    # 📌 DH-MACRO-FETCH-BREAKER（有意識的接鏈）：本批最新，先換回；⛔ 不動本表與基底 sha。
    from tests.test_pmi_range_revert_chain import pmi_range_revert_for
    code = pmi_range_revert_for(file_path, code)
    from tests.test_macro_breaker_revert_chain import macro_breaker_revert_for
    code = macro_breaker_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = INTRADAY_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} INTRADAY 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_intraday_revert_is_exact_base_source():
    for rel, sha in INTRADAY_BASE_SHA.items():
        code = intraday_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == sha, rel
        assert intraday_revert_for(rel, code) == code


def test_intraday_anchors_present_once_and_never_in_base():
    for rel, pairs in INTRADAY_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = intraday_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_intraday_revert_ignores_other_files():
    assert intraday_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_intraday_first():
    """三條鏈的鏈頭都必須先呼叫本節（再處理自己的表）。"""
    import inspect

    from tests.test_c1_observability import c1_revert_for
    from tests.test_issue1208_pr2_revert_chain import i1208pr2_revert_for
    from tests.test_w_mm_revert_chain import mm_revert_for
    for fn in (c1_revert_for, i1208pr2_revert_for, mm_revert_for):
        src = inspect.getsource(fn)
        assert "intraday_revert_for(" in src, fn.__name__
