"""test_fh_b5y_revert_chain.py — FH-B5Y（5 年現金流量允當比率：科目缺失不當真零；三態＋逐年覆蓋＋存貨改 Q31 (ii) 資產負債表餘額；引擎新增 capex_missing／inventory_year_missing／inventory_source_mixed／*_sign_unproven／duplicate_conflict 原因碼映射；oracle v2 K1–K20）的還原鏈新頭節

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
                                              '                                           '
                                              'cf_inv_years=frozenset(), *, _log=print) -> "tuple[str, '
                                              'float]":\n'
                                              '    """5 年存貨增加額＝Σ max(年末餘額_y − 年末餘額_{y−1}, 0)（GPT Q31 (ii)；P1 '
                                              'oracle v2 K1–K20）。回 `(state, value)`：\n'
                                              "      'present'        ：6 個年末餘額皆有、非負 → "
                                              'value＝正增加額加總（五年全減＝0.0，真 0 合法）\n'
                                              "      'absent'         ：6 個年末資產負債表皆取得（非空）且皆無存貨科目 → 結構性無存貨 → "
                                              '0.0（K13a）；且 CF 亦無存貨變動 alias 列\n'
                                              "      'year_missing'   ：某年末資產負債表整表缺（K13b）／存貨餘額缺年（K12）／BS 取不到 "
                                              '→ 不可判定（inventory_year_missing）\n'
                                              "      'source_mixed'   ：BS 存貨餘額只有部分年份，缺的年份只有 CF alias → "
                                              '不得拼接（inventory_source_mixed，K15a）\n'
                                              "      'sign_unproven'  ：BS 無存貨而僅有 CF 存貨變動 alias（符號未證，不得 "
                                              'abs／max 推出，K15b）／餘額為負 → inventory_sign_unproven\n'
                                              "      'conflict'       ：同年末多個存貨別名值衝突 → duplicate_conflict\n"
                                              '    ⛔ 不以 CF 存貨變動 alias 代替餘額；同年末多個別名值相同＝同一事實只計一次。\n'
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
                                              '            return "year_missing", 0.0\n'
                                              '        _bs = pd.DataFrame(_j["data"])\n'
                                              '        if not {"date", "type", "value"} <= '
                                              'set(_bs.columns):\n'
                                              '            return "year_missing", 0.0\n'
                                              '        _bs["date"] = pd.to_datetime(_bs["date"], '
                                              'errors="coerce")\n'
                                              '        _bs = _bs[_bs["date"].dt.month == 12].copy()          '
                                              '# 年末（12 月）餘額；與 CF 年度報表同口徑，季末列不計\n'
                                              '        _bs["year"] = _bs["date"].dt.year\n'
                                              '        _bs["value"] = pd.to_numeric(_bs["value"], '
                                              'errors="coerce")\n'
                                              '        _need = sorted({int(y) for y in years} | {int(y) - 1 '
                                              'for y in years})\n'
                                              '        _tables = {int(y) for y in '
                                              '_bs["year"].dropna().unique()}\n'
                                              '        if any(y not in _tables for y in '
                                              '_need):               # 某年末資產負債表整表缺 → 不可判定（不得當 0）\n'
                                              '            return "year_missing", 0.0\n'
                                              '        _by_year: dict = {}\n'
                                              '        for _y, _g in _bs.groupby("year"):\n'
                                              '            for _k in FINMIND_FS_INV_KEYS:                    '
                                              '# 優先序：先中先得；同別名多列值相同＝同一事實，值衝突＝不可判定\n'
                                              '                _m = _g["type"].eq(_k)\n'
                                              '                if "origin_name" in _g.columns:\n'
                                              '                    _m = _m | _g["origin_name"].eq(_k)\n'
                                              '                _v = _g.loc[_m, "value"].dropna()\n'
                                              '                if not _v.empty:\n'
                                              '                    if _v.nunique() > 1:\n'
                                              '                        return "conflict", 0.0\n'
                                              '                    _by_year[int(_y)] = float(_v.iloc[0])\n'
                                              '                    break\n'
                                              '        _have = [y for y in _need if y in _by_year]\n'
                                              '        if not _have:                                         '
                                              '# 6 個年末表皆在、皆無存貨科目\n'
                                              '            return ("sign_unproven" if cf_inv_years else '
                                              '"absent"), 0.0\n'
                                              '        if len(_have) < len(_need):                           '
                                              '# 部分年份有餘額\n'
                                              '            return ("source_mixed" if any(y in cf_inv_years '
                                              'for y in _need if y not in _by_year) else "year_missing"), '
                                              '0.0\n'
                                              '        if any(_by_year[y] < 0 for y in _need):\n'
                                              '            return "sign_unproven", 0.0\n'
                                              '        return "present", float(sum(max(_by_year[int(y)] - '
                                              '_by_year[int(y) - 1], 0.0) for y in years))\n'
                                              '    except Exception as _e:   # noqa: BLE001 — BS '
                                              '失敗只讓存貨項不可判定，不拖垮 CF 主流程\n'
                                              '        _log(f"[5yr CF] {stock_code} '
                                              '存貨餘額取得失敗：{type(_e).__name__}: {scrub_secrets(str(_e))}")\n'
                                              '        return "year_missing", 0.0\n'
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
                                             ('        def _sum_opt(aliases=None, mask=None, *, '
                                              'fuzzy=False):\n'
                                              '            """同時比對 type（英文 IFRS）與 origin_name（中文科目）兩欄。\n'
                                              '            原版只比對 type，導致中文 alias 永遠白寫；此修法治本（治 6770 OCF=0）。\n'
                                              '\n'
                                              '            回 `(state, total, years, flags)`（FH-B5Y；40·§1 '
                                              'Fail Loud, Never Fake；Missing≠0；P1 oracle v2）：\n'
                                              '              「列存在」判定先於加總：\n'
                                              "              state='absent'       ：沒有任何可轉數值的列（欄位缺失；total 記 "
                                              '0.0 僅供舊欄位相容，⛔ 不得當真零）\n'
                                              "              state='present_zero' ：有列且加總恰為 0（真零；仍是「有值」）\n"
                                              "              state='present'      ：有列且加總非 0\n"
                                              '              years：有該科目數值列的年度集合（供逐年覆蓋判定）\n'
                                              "              flags['conflict']：同年（同 12 月日期）多個別名列**值衝突** → "
                                              '不可判定（不擇一、不相加）；\n'
                                              '                                 '
                                              '完全相同的列（重抓）或值相同的別名列＝同一事實只計一次（K17／K18）\n'
                                              "              flags['pos']／['neg']：該科目是否有正／負值（供「欄位方向」判定，不盲 "
                                              'abs）\n'
                                              '            `mask` 給定時（fuzzy fallback）以該列遮罩代替別名比對；fuzzy '
                                              '只做「完全相同列去重」，不做別名衝突判定（沿舊口徑加總）。\n'
                                              '            """\n'
                                              '            if mask is None:\n'
                                              '                mask_t = df["type"].isin(aliases)\n'
                                              '                mask_o = df["origin_name"].isin(aliases) if '
                                              '"origin_name" in df.columns else False\n'
                                              '                mask = mask_t | mask_o\n'
                                              '            _sub = df.loc[mask].copy()\n'
                                              '            _sub["value"] = pd.to_numeric(_sub["value"], '
                                              'errors="coerce")\n'
                                              '            _sub = _sub[_sub["value"].notna()]\n'
                                              '            if _sub.empty:\n'
                                              '                return "absent", 0.0, frozenset(), '
                                              '{"conflict": False, "pos": False, "neg": False}\n'
                                              '            _key = [c for c in ("date", "type", '
                                              '"origin_name", "value") if c in _sub.columns]\n'
                                              '            _sub = '
                                              '_sub.drop_duplicates(subset=_key)                      # '
                                              '完全相同的列（重抓）只計一次\n'
                                              '            _conflict = False\n'
                                              '            if fuzzy:\n'
                                              '                _vals = _sub["value"]\n'
                                              '            else:\n'
                                              '                _g = _sub.groupby("date")["value"]\n'
                                              '                _conflict = bool((_g.nunique() > '
                                              '1).any())               # 同日多別名列值衝突\n'
                                              '                _vals = '
                                              '_g.first()                                       # '
                                              '同日值相同＝同一事實，只取一筆\n'
                                              '            _tot = float(_vals.sum())\n'
                                              '            _yrs = frozenset(int(y) for y in _sub["year"])\n'
                                              '            return (("present_zero" if _tot == 0 else '
                                              '"present"), _tot, _yrs,\n'
                                              '                    {"conflict": _conflict, "pos": '
                                              'bool((_vals > 0).any()), "neg": bool((_vals < 0).any())})\n'
                                              '\n'
                                              '        _st_ocf, ocf_5y, _yrs_ocf, _fl_ocf = _sum_opt(_OCF)\n'
                                              '        _st_cx, _cx_raw, _yrs_cx, _fl_cx = _sum_opt(_CAPEX)\n'
                                              '        _st_div, _div_raw, _yrs_div, _fl_div = '
                                              '_sum_opt(_DIV)\n'
                                              '        # CF 存貨變動 alias：Q31 後**不得**參與存貨增加額（符號未證）；僅用於判定「BS '
                                              '無存貨而只有 CF alias」＝inventory_sign_unproven\n'
                                              '        _st_invcf, _, _yrs_invcf, _ = _sum_opt(_INV)\n'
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
                                             ('            _st_ocf, ocf_5y, _yrs_ocf, _fl_ocf = '
                                              '_sum_opt(mask=_fuzzy_mask_ocf, fuzzy=True)\n'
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
                                              '            _st_cx, _cx_raw, _yrs_cx, _fl_cx = '
                                              '_sum_opt(mask=_fuzzy_mask, fuzzy=True)\n'
                                              '            if abs(_cx_raw) > 0:\n'
                                              "                print(f'[5yr CF] {stock_code} CapEx fuzzy "
                                              "match: {round(abs(_cx_raw)/1e3)}百萬')\n"
                                              '\n'
                                              '        # CapEx／股利：欄位方向＝現金流出（負值）。有正值（處分收入混入／整列反向／Σ 相消）＝符號未證，⛔ '
                                              '不盲 abs（K19／K20）\n'
                                              "        _cx_sign_bad = _st_cx != 'absent' and "
                                              '_fl_cx["pos"]\n'
                                              "        _div_sign_bad = _st_div != 'absent' and "
                                              '_fl_div["pos"]\n'
                                              '        capex_5y = abs(_cx_raw)\n'
                                              '        div_5y = abs(_div_raw)\n'
                                              '\n'
                                              '        # 存貨增加額（GPT Q31 (ii)）：Σ max(BS 年末餘額差, 0)；詳見 '
                                              '_inventory_increase_from_balance_sheet\n'
                                              '        _st_inv, inv_inc_5y = '
                                              '_inventory_increase_from_balance_sheet(\n'
                                              '            session, _hdrs, stock_code, [int(y) for y in '
                                              'years_avail], _yrs_invcf, _log=print)\n'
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
                                              '        # 結構化元件狀態（schema-additive；供引擎／UI 判原因，⛔ 不改既有欄位語意）\n'
                                              '        _comp_state = {"ocf": "partial_years" if _ocf_part '
                                              'else _st_ocf,\n'
                                              '                       "capex": "partial_years" if _cx_part '
                                              'else ("sign_unproven" if _cx_sign_bad else _st_cx),\n'
                                              '                       "inventory": _st_inv,\n'
                                              '                       "dividend": "sign_unproven" if '
                                              '_div_sign_bad else _st_div}\n'
                                              '\n'
                                              '        def _insufficient(reason, label, **extra):\n'
                                              '            return {**_empty, "status": "insufficient_data", '
                                              '"reason": reason, "label": label,\n'
                                              '                    "components_state": _comp_state, "years": '
                                              'len(years_avail), **extra}\n'
                                              '\n'
                                              '        # OCF 無列（alias＋fuzzy 皆無）或五年部分缺年：分子不成立，不應輸出 '
                                              '0%（會誤導為「真零」）→ insufficient_data／numerator_missing\n'
                                              '        # （OCF「有列且 Σ＝0」＝真零＝ok、ratio 0.0，B 判 Fail，不在此攔；負 '
                                              'OCF＝真實壞訊號，分子不取 abs）\n'
                                              "        if _st_ocf == 'absent' or _ocf_part:\n"
                                              "            _types_sample = list(df['type'].unique())[:3] if "
                                              'len(df) else []\n'
                                              '            print(f\'[5yr CF] {stock_code} OCF {"部分缺年" if '
                                              '_ocf_part else "無列"} even after fuzzy；FinMind types '
                                              "前3={_types_sample}')\n"
                                              '            return _insufficient("numerator_missing",\n'
                                              '                                 "分子缺失（FinMind 未提供 OCF 欄位）" '
                                              'if not _ocf_part else "分子缺失（FinMind OCF 五年中部分年份無列）",\n'
                                              '                                 denom_5y=round(denom_5y))\n'
                                              '\n'
                                              '        # 同年同事實多別名列值衝突：不擇一、不相加 → 不可判定（K17b）\n'
                                              '        if _fl_ocf["conflict"] or _fl_cx["conflict"] or '
                                              '_fl_div["conflict"] or _st_inv == \'conflict\':\n'
                                              '            return _insufficient("duplicate_conflict", '
                                              '"不可判定：同年同科目多個別名列值衝突（不擇一、不相加）", ocf_5y=round(ocf_5y))\n'
                                              '\n'
                                              '        # CapEx 無列／部分缺年：分母主項不明 → 不可判定（⛔ 不得以 0 代入而在股利／存貨小時誤判 '
                                              'Pass）；沿用既有 insufficient_data 通道\n'
                                              '        # （三項分母元件「均無列」＝既有 denominator_zero 語意，維持不變；只要有任一他項有列而 '
                                              'CapEx 無列，才是 CapEx 缺失）\n'
                                              "        if (_st_cx == 'absent' and not (_st_inv == 'absent' "
                                              "and _st_div == 'absent')) or _cx_part:\n"
                                              '            return _insufficient("capex_missing", "不可判定：CapEx '
                                              '缺失（FinMind 未提供資本支出科目或部分年份無列；非 0）", ocf_5y=round(ocf_5y))\n'
                                              '        if _cx_sign_bad:\n'
                                              '            return _insufficient("capex_sign_unproven", '
                                              '"不可判定：CapEx 符號與欄位方向（流出）不一致（處分收入混入／反向；不盲取絕對值）", '
                                              'ocf_5y=round(ocf_5y))\n'
                                              '        if _div_sign_bad:\n'
                                              '            return _insufficient("dividend_sign_unproven", '
                                              '"不可判定：現金股利符號與欄位方向（流出）不一致（不盲取絕對值）", ocf_5y=round(ocf_5y))\n'
                                              '\n'
                                              '        # 存貨（Q31 (ii)）：6 '
                                              '個年末表皆取得且皆無存貨科目＝0；缺年末表／缺年末餘額／來源混用／符號未證＝不可判定（不以 0 頂替）\n'
                                              "        if _st_inv in ('year_missing', 'source_mixed', "
                                              "'sign_unproven'):\n"
                                              '            _code = {"year_missing": '
                                              '"inventory_year_missing", "source_mixed": '
                                              '"inventory_source_mixed",\n'
                                              '                     "sign_unproven": '
                                              '"inventory_sign_unproven"}[_st_inv]\n'
                                              '            return _insufficient(_code, '
                                              '"不可判定：存貨資產負債表年末餘額不全／來源混用／符號未證（Q31：不以 0 頂替）", '
                                              'ocf_5y=round(ocf_5y))\n'
                                              '\n'
                                              '        if denom_5y == 0:\n'
                                              '            return _insufficient("denominator_zero", '
                                              '"分母為零（CapEx+存貨+股利均缺失）", ocf_5y=round(ocf_5y))\n',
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
                                              '                    "label": "分母為零（CapEx+存貨+股利均缺失）",\n'
                                              '                    "ocf_5y": round(ocf_5y), "years": '
                                              'len(years_avail)}\n'),
                                             ('            "denom_5y":   round(denom_5y),\n'
                                              '            "components_state": _comp_state,\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n',
                                              '            "denom_5y":   round(denom_5y),\n'
                                              '            "source":     '
                                              '"FinMind:TaiwanStockCashFlowsStatement:5y_annual",\n')),
 'src/services/financial_health_engine.py': (('                 "numerator_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING,\n'
                                              '                 # FH-B5Y（P1 oracle v2／AI2 裁示 22:03Z）：新原因碼 → '
                                              '既有 B 未知原因（單一對照表，label 僅供顯示）\n'
                                              '                 "capex_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING,\n'
                                              '                 "inventory_year_missing": '
                                              'B_UNKNOWN_REQUIRED_FIELD_MISSING,\n'
                                              '                 "inventory_source_mixed": '
                                              'B_UNKNOWN_BASIS_UNPROVEN,\n'
                                              '                 "inventory_sign_unproven": '
                                              'B_UNKNOWN_BASIS_UNPROVEN,\n'
                                              '                 "capex_sign_unproven": '
                                              'B_UNKNOWN_BASIS_UNPROVEN,\n'
                                              '                 "dividend_sign_unproven": '
                                              'B_UNKNOWN_BASIS_UNPROVEN,\n'
                                              '                 "duplicate_conflict": '
                                              'B_UNKNOWN_STATUS_UNRECOGNIZED}.get(b5.get("reason"), '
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
