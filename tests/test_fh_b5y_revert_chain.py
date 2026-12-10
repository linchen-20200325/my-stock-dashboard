"""test_fh_b5y_revert_chain.py — FH-B5Y（5 年現金流量允當比率：科目缺失不當真零，三態 _sum_opt＋components_state＋逐年覆蓋；引擎新增 capex_missing／inventory_partial_missing 原因碼映射）的還原鏈新頭節

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain` 的 `q30_revert_for`／`a6_revert_for` 最前（本節最新：先本節、再 Q30、再 A-6 本體、再各舊鏈）：兩函式開頭先呼叫本節 `fh_b5y_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ main 70a36a92（含 #1661 A-6、#1677 Q30 候選）（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FH_B5Y_BASE_SHA = {'src/data/stock/tw_stock_data_fetcher.py': 'e14a001bb7a34202630f093c1035f0dac5485e4be096b88c83bc8e4c77f6ff1b',
 'src/services/financial_health_engine.py': 'f8c4dec79d454c799e4968cf020d357f76950fcdc2a661ac37589aa7e33eb12a'}
FH_B5Y_REVERT_PAIRS = {'src/data/stock/tw_stock_data_fetcher.py': (('        def _sum_opt(aliases=None, mask=None):\n'
                                              '            """同時比對 type（英文 IFRS）與 origin_name（中文科目）兩欄。\n'
                                              '            原版只比對 type，導致中文 alias 永遠白寫；此修法治本（治 6770 OCF=0）。\n'
                                              '\n'
                                              '            三態（FH-B5Y；40·§1 Fail Loud, Never '
                                              'Fake；Missing≠0）：回 `(state, total, years)`。\n'
                                              '              「列存在」判定先於加總（有數值列＝存在；P1 20:55Z 規格 B）：\n'
                                              "              state='absent'       ：沒有任何可轉數值的列（欄位缺失；total 記 "
                                              '0.0 僅供舊欄位相容，⛔ 不得當真零）\n'
                                              "              state='present_zero' ：有列且加總恰為 0（真零；仍是「有值」）\n"
                                              "              state='present'      ：有列且加總非 0\n"
                                              '              years：有該科目數值列的年度集合（供逐年覆蓋判定）\n'
                                              '            `mask` 給定時（fuzzy fallback）以該列遮罩代替別名比對。\n'
                                              '            """\n'
                                              '            if mask is None:\n'
                                              '                mask_t = df["type"].isin(aliases)\n'
                                              '                mask_o = df["origin_name"].isin(aliases) if '
                                              '"origin_name" in df.columns else False\n'
                                              '                mask = mask_t | mask_o\n'
                                              '            _v = pd.to_numeric(df.loc[mask, "value"], '
                                              'errors="coerce")\n'
                                              '            _ok = _v.notna()\n'
                                              '            if not bool(_ok.any()):\n'
                                              '                return "absent", 0.0, frozenset()\n'
                                              '            _tot = float(_v[_ok].sum())\n'
                                              '            _yrs = frozenset(int(y) for y in df.loc[mask, '
                                              '"year"][_ok])\n'
                                              '            return ("present_zero" if _tot == 0 else '
                                              '"present"), _tot, _yrs\n'
                                              '\n'
                                              '        _st_ocf, ocf_5y, _yrs_ocf = _sum_opt(_OCF)\n'
                                              '        _st_cx, _cx_raw, _yrs_cx = _sum_opt(_CAPEX)\n'
                                              '        capex_5y   = abs(_cx_raw)                # CF 表通常為負值\n'
                                              '        # 存貨變化兩個方向都需算進分母（擴張用的存貨累積與消耗都是現金需求）\n'
                                              '        # （⚠️ abs(淨和) vs 僅正值之口徑＝已上拋 GPT Q31，本 PR 不改；混號資料標 '
                                              'NV）\n'
                                              '        _st_inv, _inv_raw, _yrs_inv = _sum_opt(_INV)\n'
                                              '        inv_inc_5y = abs(_inv_raw)\n'
                                              '        _st_div, _div_raw, _yrs_div = _sum_opt(_DIV)\n'
                                              '        div_5y     = abs(_div_raw)\n'
                                              '\n'
                                              '        # OCF Fuzzy '
                                              'fallback：**只在別名完全無列（absent）時**才模糊搜尋「營業活動」或 '
                                              'Operating；有列（含真零）不得被偷換\n'
                                              "        if _st_ocf == 'absent':\n",
                                              '        def _sum(aliases):\n'
                                              '            """同時比對 type（英文 IFRS）與 origin_name（中文科目）兩欄。\n'
                                              '            原版只比對 type，導致中文 alias 永遠白寫；此修法治本（治 6770 '
                                              'OCF=0）。"""\n'
                                              '            mask_t = df["type"].isin(aliases)\n'
                                              '            mask_o = df["origin_name"].isin(aliases) if '
                                              '"origin_name" in df.columns else False\n'
                                              '            mask = mask_t | mask_o\n'
                                              '            vals = pd.to_numeric(df.loc[mask, "value"], '
                                              'errors="coerce").dropna()\n'
                                              '            return float(vals.sum()) if not vals.empty else '
                                              '0.0\n'
                                              '\n'
                                              '        ocf_5y     = _sum(_OCF)\n'
                                              '        capex_5y   = abs(_sum(_CAPEX))          # CF 表通常為負值\n'
                                              '        # 存貨變化兩個方向都需算進分母（擴張用的存貨累積與消耗都是現金需求）\n'
                                              '        inv_inc_5y = abs(_sum(_INV))\n'
                                              '        div_5y     = abs(_sum(_DIV))\n'
                                              '\n'
                                              '        # OCF Fuzzy fallback：alias miss 時，從欄位中模糊搜尋「營業活動」或 '
                                              'Operating\n'
                                              '        if ocf_5y == 0:\n'),
                                             ('            _st_ocf, ocf_5y, _yrs_ocf = '
                                              '_sum_opt(mask=_fuzzy_mask_ocf)\n'
                                              '            if ocf_5y != 0:\n'
                                              "                print(f'[5yr CF] {stock_code} OCF fuzzy "
                                              "match: {round(ocf_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        # Fuzzy fallback：**只在 CapEx '
                                              '別名完全無列（absent）時**，從全欄位中模糊搜尋不動產/廠房/設備/資本支出\n'
                                              "        if _st_cx == 'absent':\n"
                                              "            _kw = ['不動產', '廠房', '設備', '固定資產', 'Property', "
                                              "'Plant', 'Equipment',\n"
                                              "                   'CapEx', 'Capital', '資本支出', '工程款', '機器']\n"
                                              "            _fuzzy_mask = df['type'].apply(\n"
                                              '                lambda t: any(k.lower() in str(t).lower() for '
                                              'k in _kw)\n'
                                              '                and t not in _OCF  # 排除 OCF 欄位\n'
                                              '            )\n'
                                              '            _st_cx, _cx_raw, _yrs_cx = '
                                              '_sum_opt(mask=_fuzzy_mask)\n'
                                              '            capex_5y = abs(_cx_raw)\n'
                                              '            if capex_5y > 0:\n'
                                              "                print(f'[5yr CF] {stock_code} CapEx fuzzy "
                                              "match: {round(capex_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        denom_5y   = capex_5y + inv_inc_5y + div_5y\n'
                                              '\n'
                                              '        # 逐年覆蓋：有列但五年中部分年份無列 ⇒ 缺年與「當年未發生」無從分辨（保守＝證據不足；GPT '
                                              'Q30(i) 缺證＝未評估）\n'
                                              '        _yset = {int(y) for y in years_avail}\n'
                                              "        _partial = lambda st, yrs: st != 'absent' and not "
                                              '_yset <= set(yrs)   # noqa: E731\n'
                                              '        _ocf_part, _cx_part, _inv_part = _partial(_st_ocf, '
                                              '_yrs_ocf), _partial(_st_cx, _yrs_cx), _partial(_st_inv, '
                                              '_yrs_inv)\n'
                                              '        # 結構化元件狀態（schema-additive；供引擎／UI 判原因，⛔ 不改既有欄位語意）\n'
                                              '        _comp_state = {"ocf": "partial_years" if _ocf_part '
                                              'else _st_ocf,\n'
                                              '                       "capex": "partial_years" if _cx_part '
                                              'else _st_cx,\n'
                                              '                       "inventory": "partial_years" if '
                                              '_inv_part else _st_inv,\n'
                                              '                       "dividend": _st_div}\n'
                                              '\n'
                                              '        # OCF 無列（alias＋fuzzy 皆無）或五年部分缺年：分子不成立，不應輸出 '
                                              '0%（會誤導為「真零」）→ insufficient_data／numerator_missing\n'
                                              '        # （OCF「有列且 Σ＝0」＝真零＝ok、ratio 0.0，B 判 Fail，不在此攔）\n'
                                              "        if _st_ocf == 'absent' or _ocf_part:\n"
                                              "            _types_sample = list(df['type'].unique())[:3] if "
                                              'len(df) else []\n'
                                              '            print(f\'[5yr CF] {stock_code} OCF {"部分缺年" if '
                                              '_ocf_part else "無列"} even after fuzzy；FinMind types '
                                              "前3={_types_sample}')\n"
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "numerator_missing",\n'
                                              '                    "label": "分子缺失（FinMind 未提供 OCF 欄位）" if '
                                              'not _ocf_part else "分子缺失（FinMind OCF 五年中部分年份無列）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "denom_5y": round(denom_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        # CapEx 無列／部分缺年：分母主項不明 → 不可判定（⛔ 不得以 0 代入而在股利／存貨小時誤判 '
                                              'Pass）；沿用既有 insufficient_data 通道\n'
                                              '        # （三項分母元件「均無列」＝既有 denominator_zero 語意，維持不變；只要有任一他項有列而 '
                                              'CapEx 無列，才是 CapEx 缺失）\n'
                                              "        if (_st_cx == 'absent' and not (_st_inv == 'absent' "
                                              "and _st_div == 'absent')) or _cx_part:\n"
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "capex_missing",\n'
                                              '                    "label": "不可判定：CapEx 缺失（FinMind '
                                              '未提供資本支出科目或部分年份無列；非 0）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "ocf_5y": round(ocf_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        # 存貨：全窗皆無列＝視為未發生（=0，與 1Q '
                                              '路徑一致）；有列但部分年份無列（早期有當期無／當期有早期無）＝不可判定\n'
                                              '        if _inv_part:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "inventory_partial_missing",\n'
                                              '                    "label": '
                                              '"不可判定：存貨科目五年中部分年份無列（缺與未發生無從分辨）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "ocf_5y": round(ocf_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        if denom_5y == 0:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "denominator_zero",\n'
                                              '                    "label": "分母為零（CapEx+存貨+股利均缺失）",\n'
                                              '                    "components_state": _comp_state,\n',
                                              '            _fuzzy_vals_ocf = '
                                              "pd.to_numeric(df.loc[_fuzzy_mask_ocf, 'value'], "
                                              "errors='coerce').dropna()\n"
                                              '            ocf_5y = float(_fuzzy_vals_ocf.sum()) if not '
                                              '_fuzzy_vals_ocf.empty else 0.0\n'
                                              '            if ocf_5y != 0:\n'
                                              "                print(f'[5yr CF] {stock_code} OCF fuzzy "
                                              "match: {round(ocf_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        # Fuzzy fallback：若 capex=0，從全欄位中模糊搜尋不動產/廠房/設備/資本支出\n'
                                              '        if capex_5y == 0:\n'
                                              "            _kw = ['不動產', '廠房', '設備', '固定資產', 'Property', "
                                              "'Plant', 'Equipment',\n"
                                              "                   'CapEx', 'Capital', '資本支出', '工程款', '機器']\n"
                                              "            _fuzzy_mask = df['type'].apply(\n"
                                              '                lambda t: any(k.lower() in str(t).lower() for '
                                              'k in _kw)\n'
                                              '                and t not in _OCF  # 排除 OCF 欄位\n'
                                              '            )\n'
                                              '            _fuzzy_vals = pd.to_numeric(df.loc[_fuzzy_mask, '
                                              "'value'], errors='coerce').dropna()\n"
                                              '            capex_5y = abs(float(_fuzzy_vals.sum())) if not '
                                              '_fuzzy_vals.empty else 0.0\n'
                                              '            if capex_5y > 0:\n'
                                              "                print(f'[5yr CF] {stock_code} CapEx fuzzy "
                                              "match: {round(capex_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        denom_5y   = capex_5y + inv_inc_5y + div_5y\n'
                                              '\n'
                                              '        # OCF=0：分子缺失，不應輸出 0%（會誤導為「真零」），改為 insufficient_data\n'
                                              '        if ocf_5y == 0:\n'
                                              "            _types_sample = list(df['type'].unique())[:3] if "
                                              'len(df) else []\n'
                                              "            print(f'[5yr CF] {stock_code} OCF=0 even after "
                                              "fuzzy；FinMind types 前3={_types_sample}')\n"
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "numerator_missing",\n'
                                              '                    "label": "分子缺失（FinMind 未提供 OCF 欄位）",\n'
                                              '                    "denom_5y": round(denom_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        if denom_5y == 0:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "denominator_zero",\n'
                                              '                    "label": "分母為零（CapEx+存貨+股利均缺失）",\n'),
                                             ('            "denom_5y":   round(denom_5y),\n'
                                              '            "components_state": _comp_state,\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n',
                                              '            "denom_5y":   round(denom_5y),\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n')),
 'src/services/financial_health_engine.py': (('                 "numerator_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING,\n'
                                              '                 # FH-B5Y：CapEx 無列／部分缺年、存貨部分缺年＝必要欄位缺（P1 '
                                              '20:55Z／AI2 裁示 E）\n'
                                              '                 "capex_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING,\n'
                                              '                 "inventory_partial_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING}.get(b5.get("reason"), '
                                              'B_UNKNOWN_INSUFFICIENT_HISTORY)\n',
                                              '                 "numerator_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING}.get(b5.get("reason"), '
                                              'B_UNKNOWN_INSUFFICIENT_HISTORY)\n'),)}


def fh_b5y_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = FH_B5Y_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} FH_B5Y 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_fh_b5y_revert_is_exact_base_source():
    assert set(FH_B5Y_REVERT_PAIRS) == set(FH_B5Y_BASE_SHA)
    for rel in sorted(FH_B5Y_REVERT_PAIRS):
        code = fh_b5y_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == FH_B5Y_BASE_SHA[rel], rel
        assert fh_b5y_revert_for(rel, code) == code, rel


def test_fh_b5y_anchors_present_once_and_never_in_base():
    for rel, pairs in FH_B5Y_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = fh_b5y_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_fh_b5y_revert_ignores_other_files():
    assert fh_b5y_revert_for("src/services/other.py", "x") == "x"


def test_q30_and_a6_entries_apply_fh_b5y_node_first():
    """鏈序：本節（最新）→ A-6 續（sink）→ A-6 本體；Q30 入口同樣先套本節。（順序鎖，D1 NIT）"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for, q30_revert_for
    a = inspect.getsource(a6_revert_for)
    assert a.index("fh_b5y_revert_for(") < a.index("a6_sink_revert_for(") < a.index("_a6_core_revert_for(")
    assert "fh_b5y_revert_for" in inspect.getsource(q30_revert_for)
