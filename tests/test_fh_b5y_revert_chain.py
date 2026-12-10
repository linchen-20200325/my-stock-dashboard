"""test_fh_b5y_revert_chain.py — FH-B5Y（5 年現金流量允當比率：科目缺失不當真零，三態 _sum_opt＋components_state）的還原鏈新頭節

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`asof_only_revert`、`station_vix_revert_for` 開頭先呼叫本節 `fh_b5y_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（5add3d78 之後）（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FH_B5Y_BASE_SHA = {'src/data/stock/tw_stock_data_fetcher.py': '25d3489a654edd017c43b70a325aec1272471e3e5dcc142d338dcad2322cff1b'}
FH_B5Y_REVERT_PAIRS = {'src/data/stock/tw_stock_data_fetcher.py': (('        def _sum_opt(aliases):\n'
                                              '            """同時比對 type（英文 IFRS）與 origin_name（中文科目）兩欄。\n'
                                              '            原版只比對 type，導致中文 alias 永遠白寫；此修法治本（治 6770 OCF=0）。\n'
                                              '\n'
                                              '            三態（FH-B5Y；40·§1 Fail Loud，Missing≠0）：回 `(state, '
                                              'value, years)`。\n'
                                              "              state='absent'       ：別名比對不到任何可轉數值的列（欄位缺失；value "
                                              '記 0.0 僅供舊欄位相容，⛔ 不得當真零）\n'
                                              "              state='present_zero' ：有列且加總恰為 0（真零）\n"
                                              "              state='present'      ：有列且加總非 0\n"
                                              '              years：有該科目數值列的年度集合（供逐年覆蓋判定）\n'
                                              '            """\n'
                                              '            mask_t = df["type"].isin(aliases)\n'
                                              '            mask_o = df["origin_name"].isin(aliases) if '
                                              '"origin_name" in df.columns else False\n'
                                              '            mask = mask_t | mask_o\n'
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
                                              '        _st_cx, _cx_raw, _yrs_cx   = _sum_opt(_CAPEX)\n'
                                              '        capex_5y   = abs(_cx_raw)                # CF 表通常為負值\n'
                                              '        # 存貨變化兩個方向都需算進分母（擴張用的存貨累積與消耗都是現金需求）\n'
                                              '        _st_inv, _inv_raw, _yrs_inv = _sum_opt(_INV)\n'
                                              '        inv_inc_5y = abs(_inv_raw)\n'
                                              '        _st_div, _div_raw, _yrs_div = _sum_opt(_DIV)\n'
                                              '        div_5y     = abs(_div_raw)\n'
                                              '\n'
                                              '        # OCF Fuzzy fallback：alias miss 時，從欄位中模糊搜尋「營業活動」或 '
                                              'Operating\n'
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
                                             ('            if not _fuzzy_vals_ocf.empty:\n'
                                              '                ocf_5y = float(_fuzzy_vals_ocf.sum())\n'
                                              "                _st_ocf = 'present_zero' if ocf_5y == 0 else "
                                              "'present'\n"
                                              '            if ocf_5y != 0:\n'
                                              "                print(f'[5yr CF] {stock_code} OCF fuzzy "
                                              "match: {round(ocf_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        # Fuzzy fallback：若 capex=0，從全欄位中模糊搜尋不動產/廠房/設備/資本支出\n'
                                              "        if _st_cx == 'absent':\n",
                                              '            ocf_5y = float(_fuzzy_vals_ocf.sum()) if not '
                                              '_fuzzy_vals_ocf.empty else 0.0\n'
                                              '            if ocf_5y != 0:\n'
                                              "                print(f'[5yr CF] {stock_code} OCF fuzzy "
                                              "match: {round(ocf_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        # Fuzzy fallback：若 capex=0，從全欄位中模糊搜尋不動產/廠房/設備/資本支出\n'
                                              '        if capex_5y == 0:\n'),
                                             ('            if not _fuzzy_vals.empty:\n'
                                              '                capex_5y = abs(float(_fuzzy_vals.sum()))\n'
                                              "                _st_cx = 'present_zero' if capex_5y == 0 else "
                                              "'present'\n"
                                              '            if capex_5y > 0:\n'
                                              "                print(f'[5yr CF] {stock_code} CapEx fuzzy "
                                              "match: {round(capex_5y/1e3)}百萬')\n"
                                              '\n'
                                              '        denom_5y   = capex_5y + inv_inc_5y + div_5y\n'
                                              '\n'
                                              '        # 存貨逐年覆蓋（FH-B5Y）：當期（窗內最新年）有值、窗內前期有缺年 ⇒ '
                                              '前期是「缺」還是「沒發生」無從分辨 → 不可判定；\n'
                                              '        # 全窗皆無存貨列 ⇒ 視為未發生（=0，與 1Q 路徑一致）；\n'
                                              '        _latest_y = max(years_avail)\n'
                                              "        _inv_gap = (_st_inv != 'absent' and int(_latest_y) in "
                                              '_yrs_inv\n'
                                              '                    and any(int(y) not in _yrs_inv for y in '
                                              'years_avail))\n'
                                              '        # 結構化元件狀態（schema-additive；供 UI／flag-open 判原因，⛔ '
                                              '不改既有欄位語意）\n'
                                              '        _comp_state = {"ocf": _st_ocf, "capex": _st_cx,\n'
                                              '                       "inventory": ("partial_years" if '
                                              '_inv_gap else _st_inv), "dividend": _st_div}\n'
                                              '\n'
                                              '        # OCF 缺失／為 0：分子不成立，不應輸出 0%（會誤導為「真零」），改為 '
                                              'insufficient_data（標籤區分「缺失」與「為 0」）\n'
                                              "        if _st_ocf != 'present':\n"
                                              "            _types_sample = list(df['type'].unique())[:3] if "
                                              'len(df) else []\n'
                                              "            print(f'[5yr CF] {stock_code} OCF {_st_ocf} even "
                                              "after fuzzy；FinMind types 前3={_types_sample}')\n"
                                              "            _absent = _st_ocf == 'absent'\n"
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "numerator_missing" if _absent else '
                                              '"numerator_zero",\n'
                                              '                    "label": "分子缺失（FinMind 未提供 OCF 欄位）" if '
                                              '_absent else "分子為 0（FinMind OCF 欄位值為 0；非缺失）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "denom_5y": round(denom_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        if denom_5y == 0:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "denominator_zero",\n'
                                              '                    "label": "分母為零（CapEx+存貨+股利均缺失）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "ocf_5y": round(ocf_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        # CapEx 缺失：分母主項不明 → 不可判定（⛔ 不得以 0 代入而在股利／存貨小時誤判 '
                                              'Pass）；沿用既有 insufficient_data 通道\n'
                                              "        if _st_cx == 'absent':\n"
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "denominator_component_missing",\n'
                                              '                    "label": "不可判定：CapEx 欄位缺失（FinMind '
                                              '未提供資本支出科目；非 0）",\n'
                                              '                    "components_state": _comp_state,\n'
                                              '                    "ocf_5y": round(ocf_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        if _inv_gap:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "denominator_component_missing",\n'
                                              '                    "label": '
                                              '"不可判定：存貨科目前期缺年（當期有值；缺與未發生無從分辨）",\n'
                                              '                    "components_state": _comp_state,\n',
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
                                              '            return {**_empty, "status": "insufficient_data",\n'
                                              '                    "label": "分子缺失（FinMind 未提供 OCF 欄位）",\n'
                                              '                    "denom_5y": round(denom_5y), "years": '
                                              'len(years_avail)}\n'
                                              '\n'
                                              '        if denom_5y == 0:\n'
                                              '            return {**_empty, "status": "insufficient_data",\n'
                                              '                    "label": "分母為零（CapEx+存貨+股利均缺失）",\n'),
                                             ('            "denom_5y":   round(denom_5y),\n'
                                              '            "components_state": _comp_state,\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n',
                                              '            "denom_5y":   round(denom_5y),\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n'))}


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


def test_a6_revert_for_applies_fh_b5y_node_first():
    """鏈序：本節（最新）→ A-6 本體 → 舊鏈；`a6_revert_for` 為所有舊鏈鏈頭共用入口。"""
    import inspect

    from tests.test_a6_revert_chain import a6_revert_for
    src = inspect.getsource(a6_revert_for)
    assert "fh_b5y_revert_for" in src and src.index("fh_b5y_revert_for") < src.index("_a6_core_revert_for")
