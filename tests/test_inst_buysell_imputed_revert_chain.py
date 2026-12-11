"""test_inst_buysell_imputed_revert_chain.py — 資料契約整頓批 C（法人 pivot buy/sell 缺值遮罩）的還原鏈新頭節

本批改動之檔被舊鏈（批 Z39／Z40／Z41 …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`z41_revert`、`z40_revert_for`、`z39_revert` 開頭先呼叫本節 `inst_buysell_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
INST_BUYSELL_BASE_SHA = {'src/data/core/data_loader_inst_fetchers.py': '6972be5e80924b0ef32260a7f877243d676a7bc584d7e90f52c090f3e9bfec9d'}
INST_BUYSELL_REVERT_PAIRS = {'src/data/core/data_loader_inst_fetchers.py': (('from src.data.proxy import fetch_url as _fetch_url_dl\n'
                                                 'from shared.secret_scrub import scrub_secrets  # noqa: '
                                                 'E402  (A-6：例外輸出一律先洗金鑰／URL query)\n'
                                                 '\n',
                                                 'from src.data.proxy import fetch_url as _fetch_url_dl\n\n'),
                                                ('def _buysell_missing_dates(df_raw: pd.DataFrame):\n'
                                                 '    """補 0 之前：{原始法人名: [buy 或 sell 為缺值的日期 YYYY-MM-DD]}；記錄失敗 '
                                                 '→ None（≠ 無缺值）。只記錄、不改值。"""\n'
                                                 '    try:\n'
                                                 "        _na = (pd.to_numeric(df_raw['buy'], "
                                                 "errors='coerce').isna()\n"
                                                 "               | pd.to_numeric(df_raw['sell'], "
                                                 "errors='coerce').isna())\n"
                                                 '        _d = '
                                                 "pd.to_datetime(df_raw['date']).dt.strftime('%Y-%m-%d')\n"
                                                 '        out: dict = {}\n'
                                                 '        for _n, _g in _d[_na].groupby(df_raw.loc[_na, '
                                                 "'name'].astype(str)):\n"
                                                 '            out[str(_n)] = sorted(set(_g))\n'
                                                 '        return out\n'
                                                 '    except Exception as _e:  # noqa: BLE001 — 記錄失敗不影響數值（以 '
                                                 'None 表達「未知」）\n'
                                                 "        print(f'[INST-IMPUTED] buy/sell 缺值遮罩記錄失敗（不影響數值）: "
                                                 "{type(_e).__name__}: {scrub_secrets(str(_e))}')\n"
                                                 '        return None\n'
                                                 '\n'
                                                 '\n'
                                                 'def _attach_buysell_imputed(pv: pd.DataFrame, imp_by_raw, '
                                                 'rn: dict) -> None:\n'
                                                 '    """把原始法人名的缺值日期映射到最終欄（外資／投信／自營商），主力合計＝三類任一補過即記；寫 '
                                                 '`pv.attrs`。\n'
                                                 '\n'
                                                 '    契約（消費端必讀）：`imputed_cells=None`＝記錄失敗；`{}`＝涵蓋欄內確認無 '
                                                 'buy/sell 缺值；`imputed_cells_cols`＝涵蓋欄。\n'
                                                 '    被 drop 的外資自營商欄不入旗標。只寫 attrs，不新增欄位、不改任何數值。\n'
                                                 '    """\n'
                                                 '    if imp_by_raw is None:\n'
                                                 "        pv.attrs['imputed_cells'] = None\n"
                                                 '        return\n'
                                                 '    try:\n'
                                                 '        cells: dict = {}\n'
                                                 '        for _raw, _dates in imp_by_raw.items():\n'
                                                 '            _col = rn.get(_raw)\n'
                                                 '            if _col is None or _col not in pv.columns:\n'
                                                 '                continue\n'
                                                 '            cells.setdefault(_col, set()).update(_dates)\n'
                                                 '        _main = set().union(*[cells.get(c, set()) for c in '
                                                 "('外資', '投信', '自營商')]) if cells else set()\n"
                                                 "        if _main and '主力合計' in pv.columns:\n"
                                                 "            cells['主力合計'] = set(_main)\n"
                                                 '        _out = {c: sorted(v) for c, v in '
                                                 'sorted(cells.items())}\n'
                                                 "        _cols = sorted(c for c in ('外資', '投信', '自營商', "
                                                 "'主力合計') if c in pv.columns)\n"
                                                 "        pv.attrs['imputed_cells'] = _out\n"
                                                 "        pv.attrs['imputed_cells_cols'] = _cols\n"
                                                 '    except Exception as _e:  # noqa: BLE001 — 記錄失敗 → '
                                                 'None（≠ 無缺值），不吞成 {}、不改任何數值\n'
                                                 "        print(f'[INST-IMPUTED] 缺值遮罩映射失敗（不影響數值）: "
                                                 "{type(_e).__name__}: {scrub_secrets(str(_e))}')\n"
                                                 "        pv.attrs['imputed_cells'] = None\n"
                                                 "        pv.attrs.pop('imputed_cells_cols', None)\n"
                                                 '\n'
                                                 '\n'
                                                 'def _normalize_inst_pivot(df_raw: pd.DataFrame) -> '
                                                 'pd.DataFrame:\n'
                                                 '    """把 FinMind/T86 原始法人 DataFrame 轉成含 外資/投信/自營商/主力合計 欄位的 '
                                                 'pivot。\n'
                                                 '    df_raw 必須有 date / name / buy / sell 欄位，單位為股。"""\n'
                                                 '    import re as _re_ni\n'
                                                 '    df_raw = df_raw.copy()\n'
                                                 '    # 資料契約整頓（#1199 c7588144851 第 2 步；AI2 裁批 C）：下方 buy／sell '
                                                 '缺值補 0 為既有取捨（數值**不動**）；\n'
                                                 '    #   這裡只在補 0 之前記錄「哪個法人、哪一天的 buy 或 sell 原為缺值」→ 回傳 '
                                                 "pv.attrs['imputed_cells']\n"
                                                 '    #   （形狀比照 DH-INST-FILL0：{欄: [YYYY-MM-DD]}；無 → {}；記錄失敗 '
                                                 '→ None，⛔ 不可當成「無缺值」）。\n'
                                                 '    _imp_by_raw = _buysell_missing_dates(df_raw)\n',
                                                 'def _normalize_inst_pivot(df_raw: pd.DataFrame) -> '
                                                 'pd.DataFrame:\n'
                                                 '    """把 FinMind/T86 原始法人 DataFrame 轉成含 外資/投信/自營商/主力合計 欄位的 '
                                                 'pivot。\n'
                                                 '    df_raw 必須有 date / name / buy / sell 欄位，單位為股。"""\n'
                                                 '    import re as _re_ni\n'
                                                 '    df_raw = df_raw.copy()\n'),
                                                ("                print(f'[INST-RENAME] 主力合計缺值 {_n_na} "
                                                 "日（外資／投信／自營商任一類當日缺值）')\n"
                                                 '    _attach_buysell_imputed(pv, _imp_by_raw, rn)\n'
                                                 '    return pv\n',
                                                 "                print(f'[INST-RENAME] 主力合計缺值 {_n_na} "
                                                 "日（外資／投信／自營商任一類當日缺值）')\n"
                                                 '    return pv\n'))}


def inst_buysell_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = INST_BUYSELL_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} INST_BUYSELL 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_inst_buysell_revert_is_exact_base_source():
    assert set(INST_BUYSELL_REVERT_PAIRS) == set(INST_BUYSELL_BASE_SHA)
    for rel in sorted(INST_BUYSELL_REVERT_PAIRS):
        code = inst_buysell_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == INST_BUYSELL_BASE_SHA[rel], rel
        assert inst_buysell_revert_for(rel, code) == code, rel


def test_inst_buysell_anchors_present_once_and_never_in_base():
    for rel, pairs in INST_BUYSELL_REVERT_PAIRS.items():
        cur_raw = (REPO / rel).read_text(encoding="utf-8")
        base = inst_buysell_revert_for(rel, cur_raw)
        # A-6 在本批之上疊 scrub：錨點以「先換回 A-6 的版本（＝main）」計一次，另要求原文至多一次（不重複）
        from tests.test_a6_revert_chain import a6_revert_for
        cur = a6_revert_for(rel, cur_raw)
        for new, old in pairs:
            assert cur.count(new) == 1 and cur_raw.count(new) <= 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_inst_buysell_revert_ignores_other_files():
    assert inst_buysell_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_inst_buysell_first():
    """Z41／Z40／Z39 三條還原鏈（覆蓋 L1 法人檔者）的入口必須先呼叫本節，再處理自己的表。"""
    import inspect

    from tests import test_batch_z39 as Z39
    from tests import test_batch_z40 as Z40
    from tests import test_batch_z41 as Z41
    for fn in (Z41.z41_revert, Z40.z40_revert_for, Z39.z39_revert):
        assert "inst_buysell_revert_for" in inspect.getsource(fn), fn.__name__
