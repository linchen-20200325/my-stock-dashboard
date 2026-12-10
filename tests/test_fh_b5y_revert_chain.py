"""test_fh_b5y_revert_chain.py — FH-B5Y（5 年現金流量允當比率：科目缺失不當真零；三態＋逐年覆蓋＋存貨改 Q31 (ii) 資產負債表餘額；引擎新增 capex_missing／inventory_partial_missing 原因碼映射）的還原鏈新頭節

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 接在 `test_a6_revert_chain` 的 `a6_revert_for`／`q30_revert_for` 最前（本節最新：fh_b5y → sink → A-6 本體；Q30 入口亦先套本節） `fh_b5y_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ main 06cf7cbe（含 #1661 A-6、#1677 Q30 候選、#1678 A-6 續）（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FH_B5Y_BASE_SHA = {'src/data/stock/tw_stock_data_fetcher.py': 'e14a001bb7a34202630f093c1035f0dac5485e4be096b88c83bc8e4c77f6ff1b',
 'src/services/financial_health_engine.py': 'f8c4dec79d454c799e4968cf020d357f76950fcdc2a661ac37589aa7e33eb12a'}
FH_B5Y_REVERT_PAIRS = {'src/data/stock/tw_stock_data_fetcher.py': (('\n'
                                              'def _inventory_increase_from_balance_sheet(session, headers: '
                                              'dict, stock_code: str, years: list,\n'
                                              '                                           *, _log=print) -> '
                                              '"tuple[str, float]":\n'
                                              '    """5 年存貨增加額＝Σ max(年末餘額_y − 年末餘額_{y−1}, 0)（GPT Q31 (ii)）。回 '
                                              '`(state, value)`：\n'
                                              "      'present'      ：每個所需年末餘額皆有、非負 → value＝正增加額加總（五年全減＝0.0，真 "
                                              '0 合法）\n'
                                              "      'absent'       ：資產負債表有列（有任何 12 月年末資料）但整段無存貨科目 → 無存貨之公司 "
                                              '→ 0.0\n'
                                              "      'partial_years'：缺所需年末餘額 → 不可判定（value 0.0 僅供舊欄位相容）\n"
                                              "      'sign_unproven'：餘額為負等符號未證 → 不可判定\n"
                                              "      'unavailable'  ：資產負債表取不到（HTTP／JSON／例外）→ 不可判定\n"
                                              '    ⛔ 不以 CF 存貨變動 alias 代替；同一年末多個別名（Inventories／存貨 …）只取 '
                                              '`FINMIND_FS_INV_KEYS` 優先序最前者，不加總。\n'
                                              '    """\n'
                                              '    import datetime\n'
                                              '    from shared.finmind_subject_aliases import '
                                              'FINMIND_FS_INV_KEYS\n'
                                              '    try:\n'
                                              '        _p = {"dataset": "TaiwanStockBalanceSheet", '
                                              '"data_id": stock_code,\n'
                                              '              "start_date": f"{min(years) - 1}-01-01",\n'
                                              '              "end_date": '
                                              'datetime.date.today().strftime("%Y-%m-%d")}\n'
                                              '        _r = session.get(FINMIND_API_URL, params=_p, '
                                              'headers=headers, timeout=(_CONNECT_TIMEOUT, _READ_TIMEOUT))\n'
                                              '        _j = _r.json()\n'
                                              '        if not isinstance(_j, dict) or _j.get("status") != '
                                              '200 or not _j.get("data"):\n'
                                              '            return "unavailable", 0.0\n'
                                              '        _bs = pd.DataFrame(_j["data"])\n'
                                              '        if not {"date", "type", "value"} <= '
                                              'set(_bs.columns):\n'
                                              '            return "unavailable", 0.0\n'
                                              '        _bs["date"] = pd.to_datetime(_bs["date"], '
                                              'errors="coerce")\n'
                                              '        _bs = _bs[_bs["date"].dt.month == 12].copy()          '
                                              '# 年末（12 月）餘額；與 CF 年度報表同口徑\n'
                                              '        if _bs.empty:\n'
                                              '            return "unavailable", 0.0\n'
                                              '        _bs["year"] = _bs["date"].dt.year\n'
                                              '        _bs["value"] = pd.to_numeric(_bs["value"], '
                                              'errors="coerce")\n'
                                              '        _by_year: dict = {}\n'
                                              '        for _y, _g in _bs.groupby("year"):\n'
                                              '            for _k in FINMIND_FS_INV_KEYS:                    '
                                              '# 優先序：先中先得，不加總別名\n'
                                              '                _m = _g["type"].eq(_k)\n'
                                              '                if "origin_name" in _g.columns:\n'
                                              '                    _m = _m | _g["origin_name"].eq(_k)\n'
                                              '                _v = _g.loc[_m, "value"].dropna()\n'
                                              '                if not _v.empty:\n'
                                              '                    _by_year[int(_y)] = float(_v.iloc[0])\n'
                                              '                    break\n'
                                              '        if not _by_year:\n'
                                              '            return "absent", 0.0\n'
                                              '        _need = sorted({int(y) for y in years} | {int(y) - 1 '
                                              'for y in years})\n'
                                              '        if any(y not in _by_year for y in _need):\n'
                                              '            return "partial_years", 0.0\n'
                                              '        if any(_by_year[y] < 0 for y in _need):\n'
                                              '            return "sign_unproven", 0.0\n'
                                              '        return "present", float(sum(max(_by_year[int(y)] - '
                                              '_by_year[int(y) - 1], 0.0) for y in years))\n'
                                              '    except Exception as _e:   # noqa: BLE001 — BS '
                                              '失敗只讓存貨項不可判定，不拖垮 CF 主流程\n'
                                              '        _log(f"[5yr CF] {stock_code} '
                                              '存貨餘額取得失敗：{type(_e).__name__}: {scrub_secrets(str(_e))}")\n'
                                              '        return "unavailable", 0.0\n'
                                              '\n'
                                              '\n'
                                              '@st.cache_data(ttl=TTL_7DAY, show_spinner=False, '
                                              'max_entries=64)\n',
                                              '\n'
                                              '@st.cache_data(ttl=TTL_7DAY, show_spinner=False, '
                                              'max_entries=64)\n'),
                                             ('      inv_inc_5y : float  5年存貨增加額＝Σ max(年末餘額_y−年末餘額_{y−1}, '
                                              '0)（千；GPT Q31 (ii)，取資產負債表餘額）\n',
                                              '      inv_inc_5y : float  5年存貨增加額加總（千，僅正值）\n'),
                                             ('        def _sum_opt(aliases=None, mask=None):\n'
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
                                              '        # 存貨增加額（GPT Q31 (ii)，c7581270667 21:45Z）：Σ_{y∈5年} '
                                              'max(年末存貨餘額_y − 年末存貨餘額_{y-1}, 0)\n'
                                              '        #   ——**資產負債表餘額**逐年差，不是 CF 存貨變動 alias（CF '
                                              '變動可因匯率／併購≠餘額差，未證不得混用；⛔ 不 abs、不五年淨額 floor）。\n'
                                              '        #   缺任一年末餘額／餘額為負（符號未證）／資產負債表取不到＝不可判定（Q30：不以 0 '
                                              '頂替）；五年全減＝真 0 合法；\n'
                                              '        #   BS 有列但整段無存貨科目＝無存貨之公司＝0。\n'
                                              '        _st_inv, inv_inc_5y = '
                                              '_inventory_increase_from_balance_sheet(\n'
                                              '            session, _hdrs, stock_code, [int(y) for y in '
                                              'years_avail], _log=print)\n'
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
                                              '        _ocf_part, _cx_part = _partial(_st_ocf, _yrs_ocf), '
                                              '_partial(_st_cx, _yrs_cx)\n'
                                              "        _inv_part = _st_inv in ('partial_years', "
                                              "'sign_unproven', 'unavailable')   # 存貨餘額缺年／符號未證／BS 取不到\n"
                                              '        # 結構化元件狀態（schema-additive；供引擎／UI 判原因，⛔ 不改既有欄位語意）\n'
                                              '        _comp_state = {"ocf": "partial_years" if _ocf_part '
                                              'else _st_ocf,\n'
                                              '                       "capex": "partial_years" if _cx_part '
                                              'else _st_cx,\n'
                                              '                       "inventory": _st_inv,\n'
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
                                              '        # 存貨：資產負債表餘額逐年差（Q31 (ii)）；BS 有列但無存貨科目＝0；缺年末餘額／符號未證／BS '
                                              '取不到＝不可判定\n'
                                              '        if _inv_part:\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": "inventory_partial_missing",\n'
                                              '                    "label": '
                                              '"不可判定：存貨資產負債表年末餘額不全／符號未證／取不到（Q31：不以 0 頂替）",\n'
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
    # 巢狀＝由內而外執行：fh_b5y（最新）→ sink → A-6 本體
    assert "_a6_core_revert_for(file_path, a6_sink_revert_for(file_path, fh_b5y_revert_for(file_path, code)))" in a
    assert "fh_b5y_revert_for" in inspect.getsource(q30_revert_for)
