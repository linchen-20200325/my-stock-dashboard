"""tests/test_macro_breaker_revert_chain.py — DH-MACRO-FETCH-BREAKER 的還原鏈新頭節。

本批改 `src/services/dividend_station_service.py`（Sharpe rf 來源揭露）、`src/data/macro/macro_snapshot.py`（FRED 無 key 略過／catalog 斷路器）與 `src/data/macro/tw_macro.py`（TBI／catalog 斷路器）。
這兩檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102…；INTRADAY／C1／I1208PR2／MM…）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`asof_only_revert`、`station_vix_revert_for`、`intraday_revert_for` 開頭先呼叫本節 `macro_breaker_revert_for`
（比照 STATION-VIX／INTRADAY 接鏈作法；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前該檔內容（分支基底；可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MACRO_BREAKER_BASE_SHA = {'src/data/macro/macro_snapshot.py': '8529a655767c1920e841ae1c1ad6113c919bd8239f4a333740f9d9522ff29a47',
 'src/data/macro/tw_macro.py': 'c136c1f283d85078455049bba15c1387f78ad36738e7609ebdb2028c52a388ce',
 'src/services/dividend_station_service.py': 'c8ad77001ea97ad63937276285e3a5541e136619f28e37149a38637082c2dc3f'}
MACRO_BREAKER_REVERT_PAIRS = {'src/data/macro/macro_snapshot.py': (("        _fp_m1 = {'api_key': fred_api_key} if fred_api_key "
                                       'else {}\n'
                                       "        _fred_base_p = {'file_type': 'json', 'sort_order': "
                                       "'asc', 'limit': 36, **_fp_m1}\n"
                                       '        # 無 key 的 FRED API 必回 HTTP 400「api_key is not '
                                       'set」＝確定性失敗 → 不發請求（無效外連）\n'
                                       '        _fred_m1b_r = '
                                       "(_fu_m1('https://api.stlouisfed.org/fred/series/observations',\n"
                                       "                              params={'series_id': "
                                       "'MYAGM1TWA189S', **_fred_base_p},\n"
                                       '                              timeout=12, attempts=1) if '
                                       'fred_api_key else None)\n'
                                       '        _fred_m2_r = '
                                       "(_fu_m1('https://api.stlouisfed.org/fred/series/observations',\n"
                                       "                             params={'series_id': "
                                       "'MYAGM2TWA189S', **_fred_base_p},\n"
                                       '                             timeout=12, attempts=1) if '
                                       'fred_api_key else None)\n'
                                       '        if _fred_m1b_r is None or _fred_m2_r is None:\n'
                                       "            raise ValueError('FRED API 略過（未設 "
                                       "FRED_API_KEY，無 key 必回 400）' if not fred_api_key\n"
                                       "                             else 'FRED fetch_url 回傳 "
                                       "None')\n"
                                       "        print('[M1B/FRED] M1 OK M2 OK')\n"
                                       '        _obs_m1 = [o for o in '
                                       "_fred_m1b_r.json().get('observations', [])\n",
                                       "        _fp_m1 = {'api_key': fred_api_key} if fred_api_key "
                                       'else {}\n'
                                       "        _fred_base_p = {'file_type': 'json', 'sort_order': "
                                       "'asc', 'limit': 36, **_fp_m1}\n"
                                       '        _fred_m1b_r = '
                                       "_fu_m1('https://api.stlouisfed.org/fred/series/observations',\n"
                                       "                             params={'series_id': "
                                       "'MYAGM1TWA189S', **_fred_base_p},\n"
                                       '                             timeout=12, attempts=1)\n'
                                       '        _fred_m2_r = '
                                       "_fu_m1('https://api.stlouisfed.org/fred/series/observations',\n"
                                       "                            params={'series_id': "
                                       "'MYAGM2TWA189S', **_fred_base_p},\n"
                                       '                            timeout=12, attempts=1)\n'
                                       '        if _fred_m1b_r is None or _fred_m2_r is None:\n'
                                       "            raise ValueError('FRED fetch_url 回傳 None')\n"
                                       "        print('[M1B/FRED] M1 OK M2 OK')\n"
                                       '        _obs_m1 = [o for o in '
                                       "_fred_m1b_r.json().get('observations', [])\n"),
                                      ('        if fred_api_key:\n'
                                       "            _cpi_p['api_key'] = fred_api_key\n"
                                       '        _rc1 = '
                                       "(_fu_cpi('https://api.stlouisfed.org/fred/series/observations',\n"
                                       '                        params=_cpi_p, timeout=12, '
                                       'attempts=1) if fred_api_key else None)\n'
                                       '        print(f\'[Macro/CPI/FRED-API] response={"OK" if '
                                       '_rc1 else ("None" if fred_api_key else "skip(未設 '
                                       'FRED_API_KEY，無 key 必回 400)")}\')\n'
                                       '        if _rc1 is not None:\n'
                                       '            _obs_c = [o for o in '
                                       "_rc1.json().get('observations', [])\n",
                                       '        if fred_api_key:\n'
                                       "            _cpi_p['api_key'] = fred_api_key\n"
                                       '        _rc1 = '
                                       "_fu_cpi('https://api.stlouisfed.org/fred/series/observations',\n"
                                       '                       params=_cpi_p, timeout=12, '
                                       'attempts=1)\n'
                                       '        print(f\'[Macro/CPI/FRED-API] response={"OK" if '
                                       '_rc1 else "None"}\')\n'
                                       '        if _rc1 is not None:\n'
                                       '            _obs_c = [o for o in '
                                       "_rc1.json().get('observations', [])\n"),
                                      ('        if fred_api_key:\n'
                                       "            _ff_p['api_key'] = fred_api_key\n"
                                       '        _rc1 = '
                                       "(_fu_ff('https://api.stlouisfed.org/fred/series/observations',\n"
                                       '                       params=_ff_p, timeout=12, '
                                       'attempts=1) if fred_api_key else None)\n'
                                       '        if not fred_api_key:\n'
                                       "            _ff_errs.append('FRED-API:skip(無 FRED key)')\n"
                                       '        print(f\'[Macro/FedFunds/FRED-API] response={"OK" '
                                       'if _rc1 else ("None" if fred_api_key else "skip(未設 '
                                       'FRED_API_KEY，無 key 必回 400)")}\')\n'
                                       '        if _rc1 is not None:\n'
                                       '            _obs_f = [o for o in '
                                       "_rc1.json().get('observations', [])\n",
                                       '        if fred_api_key:\n'
                                       "            _ff_p['api_key'] = fred_api_key\n"
                                       '        _rc1 = '
                                       "_fu_ff('https://api.stlouisfed.org/fred/series/observations',\n"
                                       '                      params=_ff_p, timeout=12, '
                                       'attempts=1)\n'
                                       '        print(f\'[Macro/FedFunds/FRED-API] response={"OK" '
                                       'if _rc1 else "None"}\')\n'
                                       '        if _rc1 is not None:\n'
                                       '            _obs_f = [o for o in '
                                       "_rc1.json().get('observations', [])\n"),
                                      ('            '
                                       "_ex_errs.append(f'customs-direct/6053:{type(_e_direct).__name__}')\n"
                                       '        # ② 回退:data.gov.tw catalog metadata → 解析 resource '
                                       'URL(catalog 偶爾活)\n'
                                       '        _ex_round: dict = {}     # 單一 ID 404 '
                                       '不算端點故障；整輪全失敗才記一次（tw_macro._dgtw_round_end）\n'
                                       '        for _meta_url_ex in (\n'
                                       '            '
                                       "'https://data.gov.tw/api/v2/rest/dataset/6053',\n",
                                       '            '
                                       "_ex_errs.append(f'customs-direct/6053:{type(_e_direct).__name__}')\n"
                                       '        # ② 回退:data.gov.tw catalog metadata → 解析 resource '
                                       'URL(catalog 偶爾活)\n'
                                       '        for _meta_url_ex in (\n'
                                       '            '
                                       "'https://data.gov.tw/api/v2/rest/dataset/6053',\n"),
                                      ('                # 收 10s×1 fast-fail 進 orchestrator 70s '
                                       'budget(v19.116 的 25s×2×2URL=100s\n'
                                       '                # 是撐爆 budget → export block 被砍 → 待取得 '
                                       '的主因之一)。\n'
                                       '                from src.data.macro.tw_macro import '
                                       'dgtw_catalog_get as _dgtw_get_ex   # 斷路器包裝（catalog 退役）\n'
                                       '                _rm_ex = _dgtw_get_ex(_meta_url_ex, '
                                       'dataset_level=True, round_=_ex_round, timeout=10, '
                                       'attempts=1,\n'
                                       "                                      headers={'Accept': "
                                       "'application/json'})\n"
                                       '                if _rm_ex is None or _rm_ex.status_code != '
                                       '200:\n'
                                       '                    continue\n',
                                       '                # 收 10s×1 fast-fail 進 orchestrator 70s '
                                       'budget(v19.116 的 25s×2×2URL=100s\n'
                                       '                # 是撐爆 budget → export block 被砍 → 待取得 '
                                       '的主因之一)。\n'
                                       '                _rm_ex = _fu_ex(_meta_url_ex, timeout=10, '
                                       'attempts=1,\n'
                                       "                                headers={'Accept': "
                                       "'application/json'})\n"
                                       '                if _rm_ex is None or _rm_ex.status_code != '
                                       '200:\n'
                                       '                    continue\n'),
                                      ('            except Exception:\n'
                                       '                continue\n'
                                       '        from src.data.macro.tw_macro import '
                                       '_dgtw_round_end as _dgtw_round_end_ex\n'
                                       '        _dgtw_round_end_ex(_ex_round)\n'
                                       "        _ex_errs.append('data.gov.tw/6053:metadata/CSV "
                                       "無回應或欄位不符')\n"
                                       '    except Exception as _e_dgtw:\n',
                                       '            except Exception:\n'
                                       '                continue\n'
                                       "        _ex_errs.append('data.gov.tw/6053:metadata/CSV "
                                       "無回應或欄位不符')\n"
                                       '    except Exception as _e_dgtw:\n')),
 'src/data/macro/tw_macro.py': (('    parse_cbc_ef15m01,\n'
                                 ')\n'
                                 'from shared.endpoint_breaker import BREAKER as _BRK, '
                                 'KEY_DGTW_CATALOG, KEY_DGTW_SEARCH, KEY_FINMIND_TBI\n'
                                 'from src.data.proxy import fetch_url\n'
                                 '\n',
                                 '    parse_cbc_ef15m01,\n'
                                 ')\n'
                                 'from src.data.proxy import fetch_url\n'
                                 '\n'),
                                ('\n'
                                 '\n'
                                 'def dgtw_catalog_get(url: str, *, key: str = KEY_DGTW_CATALOG, '
                                 'dataset_level: bool = False,\n'
                                 '                     round_: Optional[dict] = None, **kw):\n'
                                 '    """data.gov.tw catalog（metadata／search）專用抓取：行程內斷路器包一層 '
                                 '`fetch_url`。\n'
                                 '\n'
                                 '    log 實證（12-07／12-08／12-09 三日一致）v1／v2 catalog 全 '
                                 '404＝端點退役，而候選泛掃每日 ≥24～64 次必死請求。\n'
                                 '    計數語意（O1／AI2 裁示：單一候選 ID 404≠端點故障，避免端點局部恢復時誤斷、跳過可用候選）：\n'
                                 '      · 連線錯誤／逾時／5xx／其他非 200（status None 含）→ 端點故障，逐次計失敗，連續 2 '
                                 '次即斷；\n'
                                 '      · `dataset_level=True`（單一 dataset ID 的 metadata）的 '
                                 '**404＝該資料集不存在**，不單獨計失敗；\n'
                                 '        改由呼叫端以 `round_`（同一輪探測的計數 dict）彙總——**整輪探測全部失敗才記一次**（見 '
                                 '`_dgtw_round_end`）；\n'
                                 '      · search 與 metadata 用不同 key（search 端點退役不連帶跳過 metadata '
                                 '候選）；任何 200 → 該 key 重置。\n'
                                 '    斷開後回 None（等同原本失敗語意，caller 的 `_r is None → continue` '
                                 '路徑不變）；TTL 後自動半開。\n'
                                 '    **不含**資源／ZIP 下載（非 catalog）。\n'
                                 '    """\n'
                                 '    if _BRK.is_open(key):\n'
                                 '        return None\n'
                                 '    _st: dict = {}\n'
                                 '    _r = fetch_url(url, status_out=_st, **kw)\n'
                                 '    if round_ is not None:\n'
                                 "        round_['tried'] = round_.get('tried', 0) + 1\n"
                                 "    if _r is not None and getattr(_r, 'status_code', 0) == 200:\n"
                                 '        _BRK.record_success(key)\n'
                                 '        if round_ is not None:\n'
                                 "            round_['ok'] = round_.get('ok', 0) + 1\n"
                                 '        return _r\n'
                                 "    if dataset_level and _st.get('status') == 404:\n"
                                 '        return None                                  # '
                                 '該資料集不存在：不計端點故障（整輪彙總另記）\n'
                                 '    if _BRK.record_failure(key, f"HTTP {_st.get(\'status\', '
                                 '\'None\')} {url[:60]}"):\n'
                                 '        print(f"[tw_macro/dgtw] ⚠️ data.gov.tw catalog '
                                 '連續失敗（{_BRK.reason(key)}）"\n'
                                 '              f"→ 本 run 暫停該類請求（端點疑似退役；TTL 後自動重試）")\n'
                                 '    return None\n'
                                 '\n'
                                 '\n'
                                 'def _dgtw_round_end(round_: dict) -> None:\n'
                                 '    """一輪 catalog 探測結束：有嘗試、零成功＝整輪全失敗 → 記一次端點失敗（連 2 輪才斷）。"""\n'
                                 "    if round_.get('tried', 0) > 0 and round_.get('ok', 0) == 0:\n"
                                 '        if _BRK.record_failure(KEY_DGTW_CATALOG, f"整輪 '
                                 '{round_[\'tried\']} 個 catalog 探測全失敗"):\n'
                                 '            print(f"[tw_macro/dgtw] ⚠️ data.gov.tw catalog 連續 2 '
                                 '輪整輪失敗（{_BRK.reason(KEY_DGTW_CATALOG)}）"\n'
                                 '                  f"→ 本 run 暫停 catalog 請求（端點疑似退役；TTL 後自動重試）")\n'
                                 '\n'
                                 '\n'
                                 'def _dgtw_search_dataset_ids(keyword: str, label: str = "") -> '
                                 'list[str]:\n'
                                 '    """v18.177：data.gov.tw search API 找關鍵字對應 dataset ID list。\n',
                                 '\n'
                                 '\n'
                                 'def _dgtw_search_dataset_ids(keyword: str, label: str = "") -> '
                                 'list[str]:\n'
                                 '    """v18.177：data.gov.tw search API 找關鍵字對應 dataset ID list。\n'),
                                ('    for _su in _DGTW_SEARCH_URLS:\n'
                                 '        try:\n'
                                 '            _r = dgtw_catalog_get(_su, key=KEY_DGTW_SEARCH, '
                                 "params={'q': keyword, 'limit': 20},\n"
                                 '                                  timeout=10, attempts=1,\n'
                                 "                                  headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r is None or _r.status_code != 200:\n'
                                 '                continue\n',
                                 '    for _su in _DGTW_SEARCH_URLS:\n'
                                 '        try:\n'
                                 "            _r = fetch_url(_su, params={'q': keyword, 'limit': "
                                 '20},\n'
                                 '                            timeout=10, attempts=1,\n'
                                 "                            headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r is None or _r.status_code != 200:\n'
                                 '                continue\n'),
                                ('\n'
                                 'def _dgtw_fetch_dataset_csv(ds_id: str, value_keywords: tuple,\n'
                                 '                             label: str = "", _round: '
                                 'Optional[dict] = None) -> Optional[pd.DataFrame]:\n'
                                 '    """v18.177：給 dataset ID，抓 metadata 找 CSV → 解析全表 [date, '
                                 'value]。\n'
                                 '\n',
                                 '\n'
                                 'def _dgtw_fetch_dataset_csv(ds_id: str, value_keywords: tuple,\n'
                                 '                             label: str = "") -> '
                                 'Optional[pd.DataFrame]:\n'
                                 '    """v18.177：給 dataset ID，抓 metadata 找 CSV → 解析全表 [date, '
                                 'value]。\n'
                                 '\n'),
                                ('        _mu = _mu_t.format(id=ds_id)\n'
                                 '        try:\n'
                                 '            _r_meta = dgtw_catalog_get(_mu, dataset_level=True, '
                                 'round_=_round, timeout=10, attempts=1,\n'
                                 "                                       headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r_meta is None or _r_meta.status_code != 200:\n'
                                 '                continue\n',
                                 '        _mu = _mu_t.format(id=ds_id)\n'
                                 '        try:\n'
                                 '            _r_meta = fetch_url(_mu, timeout=10, attempts=1,\n'
                                 "                                 headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r_meta is None or _r_meta.status_code != 200:\n'
                                 '                continue\n'),
                                ('    回 DataFrame[date, value(分數), color(官方燈號)]。\n'
                                 '    """\n'
                                 '    _zr: dict = {}\n'
                                 '    for _mu_t in _DGTW_DATASET_META_URLS:\n'
                                 '        _mu = _mu_t.format(id=_NDC_ZIP_DATASET_ID)\n'
                                 '        try:\n'
                                 '            _r_meta = dgtw_catalog_get(_mu, dataset_level=True, '
                                 'round_=_zr, timeout=10, attempts=1,\n'
                                 "                                       headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r_meta is None or _r_meta.status_code != 200:\n'
                                 '                continue\n',
                                 '    回 DataFrame[date, value(分數), color(官方燈號)]。\n'
                                 '    """\n'
                                 '    for _mu_t in _DGTW_DATASET_META_URLS:\n'
                                 '        _mu = _mu_t.format(id=_NDC_ZIP_DATASET_ID)\n'
                                 '        try:\n'
                                 '            _r_meta = fetch_url(_mu, timeout=10, attempts=1,\n'
                                 "                                headers={'Accept': "
                                 "'application/json'})\n"
                                 '            if _r_meta is None or _r_meta.status_code != 200:\n'
                                 '                continue\n'),
                                ("            print(f'[tw_macro/dgtw/{label}] 6099 ZIP 失敗: "
                                 "{type(_e).__name__}: {_e}')\n"
                                 '            continue\n'
                                 '    _dgtw_round_end(_zr)\n'
                                 '    return None\n'
                                 '\n',
                                 "            print(f'[tw_macro/dgtw/{label}] 6099 ZIP 失敗: "
                                 "{type(_e).__name__}: {_e}')\n"
                                 '            continue\n'
                                 '    return None\n'
                                 '\n'),
                                ('    任一命中且回 DataFrame[date, value] 即返；全失敗回 None。\n'
                                 '    """\n'
                                 '    _round: dict = {}      # 同一輪 metadata 探測計數：整輪全失敗才記一次端點失敗（單一 '
                                 'ID 404 不算）\n'
                                 '    # 路徑 1：search API\n'
                                 '    for _kw in keywords:\n'
                                 '        _ids = _dgtw_search_dataset_ids(_kw, label=label)\n'
                                 '        for _did in _ids:\n'
                                 '            _df = _dgtw_fetch_dataset_csv(_did, value_keywords, '
                                 'label=label, _round=_round)\n'
                                 '            if _df is not None and not _df.empty:\n'
                                 '                return _df\n'
                                 '    # 路徑 2：probe candidate IDs\n'
                                 '    for _did in candidate_ids:\n'
                                 '        _df = _dgtw_fetch_dataset_csv(_did, value_keywords, '
                                 'label=label, _round=_round)\n'
                                 '        if _df is not None and not _df.empty:\n'
                                 '            return _df\n'
                                 '    _dgtw_round_end(_round)\n'
                                 '    return None\n'
                                 '\n',
                                 '    任一命中且回 DataFrame[date, value] 即返；全失敗回 None。\n'
                                 '    """\n'
                                 '    # 路徑 1：search API\n'
                                 '    for _kw in keywords:\n'
                                 '        _ids = _dgtw_search_dataset_ids(_kw, label=label)\n'
                                 '        for _did in _ids:\n'
                                 '            _df = _dgtw_fetch_dataset_csv(_did, value_keywords, '
                                 'label=label)\n'
                                 '            if _df is not None and not _df.empty:\n'
                                 '                return _df\n'
                                 '    # 路徑 2：probe candidate IDs\n'
                                 '    for _did in candidate_ids:\n'
                                 '        _df = _dgtw_fetch_dataset_csv(_did, value_keywords, '
                                 'label=label)\n'
                                 '        if _df is not None and not _df.empty:\n'
                                 '            return _df\n'
                                 '    return None\n'
                                 '\n'),
                                ('    # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access '
                                 'log)\n'
                                 "    _hdrs = {'Authorization': f'Bearer {_tok}'} if _tok else "
                                 'None\n'
                                 '    # 斷路器：HTTP 400「level is register」＝帳號等級不足（確定性失敗，非暫時錯誤）→ '
                                 '單次即停；\n'
                                 '    # 其他失敗（逾時等）連續 2 次才停。signal／leading 兩個 caller 共用同一把。\n'
                                 '    if _BRK.is_open(KEY_FINMIND_TBI):\n'
                                 '        return None\n'
                                 '    _st_tbi: dict = {}\n'
                                 '    r = fetch_url(FINMIND_BASE, params=params, headers=_hdrs, '
                                 'timeout=15, status_out=_st_tbi)\n'
                                 '    if r is None:\n'
                                 "        _body = str(_st_tbi.get('body') or '')\n"
                                 "        _level = _st_tbi.get('status') == 400 and 'level' in "
                                 '_body.lower()\n'
                                 "        _why = ('FinMind 帳號等級不足（HTTP 400 level）—確定性失敗，非暫時錯誤；本 "
                                 "run 不再重試'\n"
                                 '                if _level else f"HTTP {_st_tbi.get(\'status\', '
                                 '\'None\')}")\n'
                                 '        _opened = _BRK.record_failure(KEY_FINMIND_TBI, _why, '
                                 'permanent=_level)\n'
                                 "        print(f'[tw_macro/TBI] ❌ FinMind TaiwanBusinessIndicator "
                                 "無回應（{_why}）')\n"
                                 '        if _opened and not _level:\n'
                                 "            print('[tw_macro/TBI] ⚠️ 連續失敗 → 本 run 暫停 TBI 請求（TTL "
                                 "後自動重試）')\n"
                                 '        return None\n'
                                 '    _BRK.record_success(KEY_FINMIND_TBI)\n'
                                 '    try:\n'
                                 '        _j = r.json()\n',
                                 '    # v19.170:憑證只走 header,不進 query string(避免落入 proxy / access '
                                 'log)\n'
                                 "    _hdrs = {'Authorization': f'Bearer {_tok}'} if _tok else "
                                 'None\n'
                                 '    r = fetch_url(FINMIND_BASE, params=params, headers=_hdrs, '
                                 'timeout=15)\n'
                                 '    if r is None:\n'
                                 "        print('[tw_macro/TBI] ❌ FinMind TaiwanBusinessIndicator "
                                 "無回應')\n"
                                 '        return None\n'
                                 '    try:\n'
                                 '        _j = r.json()\n')),
 'src/services/dividend_station_service.py': (('                elif isinstance(_q, dict) and '
                                               '_q.get("_err"):\n'
                                               '                    _row["_detail"]["ETF品質"] = '
                                               'f"資料不足（{_q[\'_err\']}）"\n'
                                               '                # 夏普的無風險利率來源（加性揭露；僅在有算夏普時出現）\n'
                                               '                if m.get("sharpe_rf_source"):\n'
                                               '                    _row["_detail"]["夏普無風險利率"] = '
                                               'str(m["sharpe_rf_source"])\n'
                                               '            _row["held"] = held\n'
                                               '            # #38：市值 = 張數 × 現價、損益% = (現價/均價-1)。§1 '
                                               '缺張數/均價/現價就不算,\n',
                                               '                elif isinstance(_q, dict) and '
                                               '_q.get("_err"):\n'
                                               '                    _row["_detail"]["ETF品質"] = '
                                               'f"資料不足（{_q[\'_err\']}）"\n'
                                               '            _row["held"] = held\n'
                                               '            # #38：市值 = 張數 × 現價、損益% = (現價/均價-1)。§1 '
                                               '缺張數/均價/現價就不算,\n'),
                                              ('        from src.compute.etf.etf_calc import '
                                               'get_risk_free_rate_pct\n'
                                               '        from src.services.etf_scoring_service '
                                               'import ensure_etf_rf_injected\n'
                                               '        _rf_live = ensure_etf_rf_injected()    # '
                                               'cached(FEDFUNDS @st.cache_data 1h);失敗回 None\n'
                                               '        _rf_ds = get_risk_free_rate_pct()\n'
                                               '        # 揭露 Sharpe 的 rf 來源（加性；數值不變）：即時 FEDFUNDS '
                                               '取不到時 etf_calc 維持政策常數 fallback，\n'
                                               '        # 不可讓使用者以為是即時利率（Missing 不得冒充觀測值）。\n'
                                               '        m["sharpe_rf_pct"] = float(_rf_ds)\n'
                                               '        m["sharpe_rf_source"] = '
                                               '("FRED/FEDFUNDS(即時)" if _rf_live is not None\n'
                                               '                                 else f"預設值 '
                                               '{float(_rf_ds):g}%（FRED 即時利率取不到，非當期觀測）")\n'
                                               '    except Exception as _e_rf:  # noqa: BLE001 — 取 '
                                               'rf 失敗 → 退 rf=0(等同修前行為),不炸\n'
                                               '        print(f"[dividend_station] {ticker} rf '
                                               '取得失敗,退 rf=0: {type(_e_rf).__name__}")\n'
                                               '        _rf_ds = 0.0\n'
                                               '        m["sharpe_rf_pct"] = 0.0\n'
                                               '        m["sharpe_rf_source"] = '
                                               '"rf=0（利率取得失敗，未扣無風險利率）"\n'
                                               '    m["sharpe"] = ds.sharpe_weekly(weekly, '
                                               'rf_pct=_rf_ds)\n'
                                               '\n',
                                               '        from src.compute.etf.etf_calc import '
                                               'get_risk_free_rate_pct\n'
                                               '        from src.services.etf_scoring_service '
                                               'import ensure_etf_rf_injected\n'
                                               '        ensure_etf_rf_injected()               # '
                                               'cached(FEDFUNDS @st.cache_data 1h)\n'
                                               '        _rf_ds = get_risk_free_rate_pct()\n'
                                               '    except Exception as _e_rf:  # noqa: BLE001 — 取 '
                                               'rf 失敗 → 退 rf=0(等同修前行為),不炸\n'
                                               '        print(f"[dividend_station] {ticker} rf '
                                               '取得失敗,退 rf=0: {type(_e_rf).__name__}")\n'
                                               '        _rf_ds = 0.0\n'
                                               '    m["sharpe"] = ds.sharpe_weekly(weekly, '
                                               'rf_pct=_rf_ds)\n'
                                               '\n'))}


def macro_breaker_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = MACRO_BREAKER_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} MACRO-BREAKER 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_macro_breaker_revert_is_exact_base_source():
    assert set(MACRO_BREAKER_REVERT_PAIRS) == set(MACRO_BREAKER_BASE_SHA)
    for rel in sorted(MACRO_BREAKER_REVERT_PAIRS):
        code = macro_breaker_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == MACRO_BREAKER_BASE_SHA[rel], rel
        assert macro_breaker_revert_for(rel, code) == code, rel


def test_macro_breaker_anchors_present_once_and_never_in_base():
    for rel, pairs in MACRO_BREAKER_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = macro_breaker_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_macro_breaker_revert_ignores_other_files():
    assert macro_breaker_revert_for("src/services/other.py", "x") == "x"


def test_chain_heads_call_macro_breaker_first():
    """各鏈頭必須先呼叫本節，再處理自己的表。"""
    import inspect

    from tests.test_asof_revert_chain import asof_only_revert
    from tests.test_intraday_bar_revert_chain import intraday_revert_for
    from tests.test_station_vix_revert_chain import station_vix_revert_for
    a = inspect.getsource(asof_only_revert)
    assert a.index("macro_breaker_revert_for") < a.index("station_vix_revert_for")
    for fn in (station_vix_revert_for, intraday_revert_for):
        assert "macro_breaker_revert_for" in inspect.getsource(fn), fn.__name__
