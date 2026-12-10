"""tests/test_w_mm_revert_chain.py — W-DATA-MACROMICRO-FAILCLOSED（MacroMicro 全站移出取數路徑，fail-closed）的還原鏈新頭節。

═══ 為什麼需要 ═══════════════════════════════════════════════════════════
本批（客戶 HOLD：MacroMicro 無權利證據）刪掉 `fetch_ndc_block` 末層「方案B」與 `fetch_ism_pmi` 的 dead「方案3」、
移除 data_registry 的 MacroMicro 登錄列與 probe 探測、並更正多處來源字樣。這些檔被舊鏈（S4／#1208 PR2／DEC-074／C1／
XVEXT…）以「新寫法 → 舊寫法」錨點還原成各自基底 sha256，並被「舊 UI 教學頁整頁 golden」逐字比對；
本批改動落在它們的比對範圍之內 ⇒ 在鏈頭**往前再接一節**：`s4_revert_for` 開頭先呼叫本節 `mm_revert_for`
（比照 S4 對 PR2 的作法；⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `eda977a1`。可重跑驗證（每檔 sha 皆應等於下表 `MM_BASE_SHA`）：

    for f in <MM_BASE_SHA 的 key>; do echo "$f $(git show eda977a1:$f | sha256sum | cut -d' ' -f1)"; done

測試不依賴 git（sha 與還原組皆寫死）。還原組由 difflib 逐區塊自動產生（含必要上下文；每個 new 片段在現行檔恰 1 次、
在基底 0 次；純刪除區塊以上下文錨定）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

MM_BASE_SHA = {'scripts/probe_tw_sources.py': '87015d573a0c7646f9462a53d57b7f7901c181872127c3eb5705f3f473c7dcd8',
 'shared/lamp_direction_thresholds.py': '7b5b26819a6220f58b89a45f00e334831b4238b94a0c780c9b4ed2e44419b358',
 'src/compute/macro/macro_helpers.py': 'd34cc14d01c56a7f5874e2187318087273442c9339fe31212c59be322438179b',
 'src/data/core/data_registry.py': 'f97180f504c8a181f9e3eceabdd828b76572f9c4a25ec1e6178d8af3e73065a9',
 'src/data/macro/macro_core.py': 'b55eb0e1a926077beabcad6230b1479928b2a1c58bb64bd06f8009945a04d781',
 'src/data/macro/macro_snapshot.py': '1e4fa2ac2ad16aede1ef9ffdf6b208eb19a03f5d0bb936e79664966b536a7a8b',
 'src/ui/pages/health_inspector.py': '5c2897c3f32990b5347a7762ab28d185eb67e5592f9c0170ca5c95c22282e240',
 'src/ui/tabs/macro/section_mid.py': '63209d2bd2043a7f4a4721852ceb309d0db6259e387c9e553821899e15d583a3',
 'src/ui/tabs/tab_edu.py': 'f6564881c3285786965ed6031cd31bdd57c901189fec2dd70dd6267bd47039cc'}

MM_REVERT_PAIRS = {'scripts/probe_tw_sources.py': (("     'https://data.gov.tw/api/v2/rest/dataset/6100', 'result'),\n"
                                  "    ('PMI|Cnyes 新聞 API(現役第7源)',\n",
                                  "     'https://data.gov.tw/api/v2/rest/dataset/6100', 'result'),\n"
                                  "    ('PMI|MacroMicro taiwan-pmi(現役第4源)',\n"
                                  "     'https://www.macromicro.me/charts/22/taiwan-pmi', 'PMI'),\n"
                                  "    ('PMI|Cnyes 新聞 API(現役第7源)',\n"),),
 'shared/lamp_direction_thresholds.py': (('  **同一次抓取、同一份 DataFrame** 的上一列帶出 additive 鍵 `prev_score` / '
                                          '`prev_date`\n'
                                          '  （兩月不相鄰 → 不帶）；StockFeel 分支只有單點 → 不帶 → 無資料。**無新增抓取**，\n'
                                          '  既有鍵值逐字不變。L5 守衛：最新點就是燈值那個 `score`（同一個 dict）。\n',
                                          '  **同一次抓取、同一份 DataFrame** 的上一列帶出 additive 鍵 `prev_score` / '
                                          '`prev_date`\n'
                                          '  （兩月不相鄰 → 不帶）；StockFeel / MacroMicro 分支只有單點 → 不帶 → '
                                          '無資料。**無新增抓取**，\n'
                                          '  既有鍵值逐字不變。L5 守衛：最新點就是燈值那個 `score`（同一個 dict）。\n'),),
 'src/compute/macro/macro_helpers.py': (('        "health":        _traced("health", f"計算值：旌旗指數（上漲佔比 5 '
                                         '日均）{HEALTH_WEIGHT_JQ * 100:g}% ＋ 大盤評分 {HEALTH_WEIGHT_SCORE * '
                                         '100:g}%", _g(warroom_summary, "health_score"), warroom_summary),\n'
                                         '        "ndc_signal":    _traced("ndc_signal", '
                                         '"國發會景氣對策信號，依序：FinMind（國發會官方鏡像）→ data.gov.tw 官方「景氣指標及燈號」→ StockFeel '
                                         '股感", _g(macro_info, "ndc_signal", "score"), macro_info),\n'
                                         '        "m1b_m2_gap":    _traced("m1b_m2_gap", "M1B 年增率減 M2 '
                                         '年增率，依序：央行公開 JSON → 央行 EF15M01 → FRED → IMF → 大盤動能代理估算", '
                                         '_g(m1b_m2_info, "gap"), m1b_m2_info),\n',
                                         '        "health":        _traced("health", f"計算值：旌旗指數（上漲佔比 5 '
                                         '日均）{HEALTH_WEIGHT_JQ * 100:g}% ＋ 大盤評分 {HEALTH_WEIGHT_SCORE * '
                                         '100:g}%", _g(warroom_summary, "health_score"), warroom_summary),\n'
                                         '        "ndc_signal":    _traced("ndc_signal", '
                                         '"國發會景氣對策信號，依序：FinMind（國發會官方鏡像）→ data.gov.tw 官方「景氣指標及燈號」→ StockFeel '
                                         '股感 → MacroMicro 財經 M 平方", _g(macro_info, "ndc_signal", "score"), '
                                         'macro_info),\n'
                                         '        "m1b_m2_gap":    _traced("m1b_m2_gap", "M1B 年增率減 M2 '
                                         '年增率，依序：央行公開 JSON → 央行 EF15M01 → FRED → IMF → 大盤動能代理估算", '
                                         '_g(m1b_m2_info, "gap"), m1b_m2_info),\n'),),
 'src/data/core/data_registry.py': (("     'state_key':None, 'pingable':False, 'ping_url':None},\n"
                                     '    # NDC 景氣燈號:FinMind TaiwanBusinessIndicator(官方鏡像,首選)\n'
                                     '    # → data.gov.tw 6099 官方 ZIP → StockFeel(StockFeel 文章有\n'
                                     '    # 1~2 月更新延遲,2026-07 實測停在 4 月號 → 曾致 101 天 stale);\n'
                                     '    # MacroMicro 末層無權利證據,已自取數路徑移除(fail-closed);原登錄列就地換成現行官方 6099 '
                                     '備援(列數與順序不變)\n'
                                     "    {'category':'🇹🇼 台灣總經', 'name':'NDC 景氣燈號（FinMind 官方鏡像）', "
                                     "'source':'FinMind',\n",
                                     "     'state_key':None, 'pingable':False, 'ping_url':None},\n"
                                     '    # NDC 景氣燈號 v19.85 三源:FinMind TaiwanBusinessIndicator(官方鏡像,首選)\n'
                                     '    # → StockFeel → MacroMicro(v10.57.0 雙源降級為 fallback;StockFeel 文章有\n'
                                     '    # 1~2 月更新延遲,2026-07 實測停在 4 月號 → 曾致 101 天 stale)\n'
                                     "    {'category':'🇹🇼 台灣總經', 'name':'NDC 景氣燈號（FinMind 官方鏡像）', "
                                     "'source':'FinMind',\n"),
                                    ("     'state_key':None, 'pingable':False, 'ping_url':None},\n"
                                     "    {'category':'🇹🇼 台灣總經', 'name':'NDC 景氣燈號（官方 data.gov.tw 6099）', "
                                     "'source':'data.gov.tw',\n"
                                     "     'endpoint':'data.gov.tw/api/v2/rest/dataset/6099',\n"
                                     "     'identifier':'NDC_signal_dgtw6099',\n"
                                     "     'frequency':'monthly', 'requires_key':None,\n",
                                     "     'state_key':None, 'pingable':False, 'ping_url':None},\n"
                                     "    {'category':'🇹🇼 台灣總經', 'name':'NDC 景氣燈號（MacroMicro）', "
                                     "'source':'MacroMicro',\n"
                                     '     '
                                     "'endpoint':'macromicro.me/collections/10/tw-monitoring-indicators-relative',\n"
                                     "     'identifier':'NDC_signal_v2_fallback',\n"
                                     "     'frequency':'monthly', 'requires_key':None,\n"),
                                    ("     'frequency':'monthly', 'requires_key':None,\n"
                                     "     'usage':'景氣指標及燈號（國發會官方 ZIP 備援；取數序在 FinMind 之後、StockFeel 之前）',\n"
                                     "     'state_key':None, 'pingable':False, 'ping_url':None},\n",
                                     "     'frequency':'monthly', 'requires_key':None,\n"
                                     "     'usage':'NDC 雙源 fallback',\n"
                                     "     'state_key':None, 'pingable':False, 'ping_url':None},\n")),
 'src/data/macro/macro_core.py': (('#   FRED NAPM / ISPMANPMI 自 2016-08 ISM 收回授權後停更，但保留以防重啟；\n'
                                   '#   ISM World 為主存活源但 HTML 結構易變動（MacroMicro 段已移除：無權利證據，fail-closed）；\n'
                                   '#   DBnomics 為 ISM JSON 鏡像（無需 key）；\n',
                                   '#   FRED NAPM / ISPMANPMI 自 2016-08 ISM 收回授權後停更，但保留以防重啟；\n'
                                   '#   MacroMicro / ISM World 為主存活源但 HTML 結構易變動；\n'
                                   '#   DBnomics 為 ISM JSON 鏡像（無需 key）；\n'),
                                  ('\n'
                                   '    # ── 方案 3：第三方財經站，無權利證據，已自取數路徑移除（fail-closed）；段號 4 起沿用歷史編號、不重排 ──\n'
                                   '\n',
                                   '\n'
                                   '    # ── 方案 3: MacroMicro 財經 M 平方（中文 HTML）──\n'
                                   '    try:\n'
                                   '        from bs4 import BeautifulSoup\n'
                                   '        for url in '
                                   "('https://www.macromicro.me/charts/950/us-ism-mfg-pmi',\n"
                                   '                    '
                                   "'https://www.macromicro.me/charts/2/economic-monitor-pmi'):\n"
                                   '            r = fetch_url(url, timeout=12, attempts=1)\n'
                                   '            if r is None:\n'
                                   '                continue\n'
                                   "            r.encoding = 'utf-8'\n"
                                   "            txt = BeautifulSoup(r.text, 'html.parser').get_text(' ', "
                                   'strip=True)\n'
                                   '            m = _re.search(\n'
                                   "                r'(?:ISM[^。]{0,40}?PMI|製造業\\s*PMI)[^。]{0,200}?'\n"
                                   '                '
                                   "r'(\\d{2}\\.\\d)[^。]{0,80}?(20\\d{2})[\\s/年-]+(\\d{1,2})',\n"
                                   '                txt)\n'
                                   '            if m:\n'
                                   '                v = float(m.group(1)); yr = m.group(2); mo = '
                                   'int(m.group(3))\n'
                                   '                if 30 <= v <= 70 and 1 <= mo <= 12:\n'
                                   "                    date = f'{yr}-{mo:02d}-01'\n"
                                   "                    print(f'[macro_core/PMI/MacroMicro] ✅ {v} "
                                   "date={date}')\n"
                                   "                    return {'value': v, 'date': date,\n"
                                   "                            'label': 'MacroMicro ISM PMI',\n"
                                   '                            # S-PROV-1 v18.296 phase 3:source 帶 chart '
                                   'ID(SSOT 精確度)\n'
                                   "                            'source': 'MacroMicro:us-ism-mfg-pmi', "
                                   "'is_proxy': False,\n"
                                   "                            'series_id': '950',\n"
                                   "                            'fetched_at': "
                                   "pd.Timestamp.now('UTC').isoformat()}\n"
                                   '    except Exception as e:\n'
                                   "        errs.append(f'MacroMicro:{type(e).__name__}')\n"
                                   "        print(f'[macro_core/PMI/MacroMicro] ❌ {e}')\n"
                                   '\n'),
                                  ('# (v19.113 拔除)_pmi_src_macromicro — 探針 run 29182317622 實錘\n'
                                   '# 該站 host 級無回應(NAS+直連皆敗,charts/22 與 /16 同域同攔),\n'
                                   '# 留著只是每輪賽跑多等一個必死源。user 核准提案②移除(§-1 實錯觸發)。\n',
                                   '# (v19.113 拔除)_pmi_src_macromicro — 探針 run 29182317622 實錘\n'
                                   '# macromicro.me host 級無回應(NAS+直連皆敗,charts/22 與 /16 同域同攔),\n'
                                   '# 留著只是每輪賽跑多等一個必死源。user 核准提案②移除(§-1 實錯觸發)。\n'),
                                  ('# 留著只是每輪賽跑多等一個必死源。user 核准提案②移除(§-1 實錯觸發)。\n'
                                   '# 2026-12 補:該站亦無權利證據(客戶 HOLD)→ 全站取數路徑一律移除、不再有任何請求(fail-closed)。\n'
                                   '\n',
                                   '# 留著只是每輪賽跑多等一個必死源。user 核准提案②移除(§-1 實錯觸發)。\n\n')),
 'src/data/macro/macro_snapshot.py': (('    只在 FinMind-TBI / 6099-ZIP 兩條分支呼叫（它們手上本來就有整段月序列）；\n'
                                       '    StockFeel 分支只有單點 → 不帶，方向列顯示無資料。\n'
                                       "    **不新增任何抓取**。回 ``{'prev_score': int, 'prev_date': 'YYYY-MM-DD'}`` "
                                       '或 ``{}``：\n',
                                       '    只在 FinMind-TBI / 6099-ZIP 兩條分支呼叫（它們手上本來就有整段月序列）；\n'
                                       '    StockFeel / MacroMicro 分支只有單點 → 不帶，方向列顯示無資料。\n'
                                       "    **不新增任何抓取**。回 ``{'prev_score': int, 'prev_date': 'YYYY-MM-DD'}`` "
                                       '或 ``{}``：\n'),
                                      ('def fetch_ndc_block() -> dict:\n'
                                       '    """NDC 景氣對策信號(FinMind-TBI + data.gov.tw 6099 + StockFeel '
                                       '三源;MacroMicro 無權利證據,已自取數路徑移除、fail-closed)。\n'
                                       '\n',
                                       'def fetch_ndc_block() -> dict:\n'
                                       '    """NDC 景氣對策信號(FinMind-TBI + StockFeel + MacroMicro 三源)。\n'
                                       '\n'),
                                      ('\n'
                                       "    print('[NDC] ⚠️ 三源皆失敗(FinMind-TBI / data.gov.tw 6099 / "
                                       "StockFeel),回 _err_ndc 標記')\n"
                                       "    return {'_err_ndc': 'FinMind-TBI + data.gov.tw 6099 + StockFeel "
                                       "三源皆失敗'}\n"
                                       '\n',
                                       '\n'
                                       '    # 方案 B: MacroMicro 財經 M 平方(UGC Charts 公開頁面)\n'
                                       '    try:\n'
                                       '        _mm_url = '
                                       "'https://www.macromicro.me/collections/10/tw-monitoring-indicators-relative'\n"
                                       '        _mm_r = _fu_ndc(_mm_url, timeout=12, attempts=1)\n'
                                       '        if _mm_r is not None:\n'
                                       "            _mm_r.encoding = 'utf-8'\n"
                                       "            _txt_mm = _BS_ndc(_mm_r.text, 'html.parser').get_text(' "
                                       "', strip=True)\n"
                                       '            _m_mm = _re_ndc.search(\n'
                                       "                r'景氣對策信號[^。]{0,200}?(\\d{1,2})\\s*分',\n"
                                       '                _txt_mm)\n'
                                       '            if _m_mm:\n'
                                       '                _sc_mm = int(_m_mm.group(1))\n'
                                       '                if 9 <= _sc_mm <= 45:\n'
                                       "                    print(f'[NDC/MacroMicro] ✅ score={_sc_mm}')\n"
                                       "                    return {'ndc_signal': {'score': _sc_mm, "
                                       "'signal': None,\n"
                                       "                                           'date': '', 'source': "
                                       "'MacroMicro'}}\n"
                                       "            print('[NDC/MacroMicro] ⚠️ 未匹配「景氣對策信號...N分」')\n"
                                       '    except Exception as _e_mm:\n'
                                       "        print(f'[NDC/MacroMicro] ❌ {type(_e_mm).__name__}: "
                                       "{_e_mm}')\n"
                                       '\n'
                                       "    print('[NDC] ⚠️ 三源皆失敗,回 _err_ndc 標記')\n"
                                       "    return {'_err_ndc': 'FinMind-TBI + StockFeel + MacroMicro "
                                       "三源皆失敗'}\n"
                                       '\n')),
 'src/ui/pages/health_inspector.py': (("           indicator='ism_pmi')\n"
                                       "    _g_add('NDC 景氣燈號',      'FinMind-TBI+data.gov.tw+StockFeel 三源', "
                                       "'monthly',\n"
                                       "           date_str=str((_ma_g.get('ndc_signal') or "
                                       "{}).get('date',''))[:10] or None,\n",
                                       "           indicator='ism_pmi')\n"
                                       "    _g_add('NDC 景氣燈號',      'StockFeel+MacroMicro 雙源', 'monthly',\n"
                                       "           date_str=str((_ma_g.get('ndc_signal') or "
                                       "{}).get('date',''))[:10] or None,\n"),
                                      ("            ('NDC 景氣燈號分數',        'ndc_signal',  'monthly', "
                                       "'_err_ndc',\n"
                                       "             'FinMind-TBI+data.gov.tw+StockFeel 三源',\n"
                                       "             'TaiwanBusinessIndicator / data.gov.tw 6099 / "
                                       "stockfeel/biz-light',           True),\n"
                                       "            ('台灣出口 YoY',           'tw_export',   'monthly', "
                                       "'_err_export',\n",
                                       "            ('NDC 景氣燈號分數',        'ndc_signal',  'monthly', "
                                       "'_err_ndc',\n"
                                       "             'FinMind-TBI+StockFeel+MacroMicro 三源',\n"
                                       "             'TaiwanBusinessIndicator / stockfeel/biz-light + "
                                       "charts/2',           True),\n"
                                       "            ('台灣出口 YoY',           'tw_export',   'monthly', "
                                       "'_err_export',\n")),
 'src/ui/tabs/macro/section_mid.py': (("                principle='國發會 9 項指標合成的景氣對策信號分數(9~45),分數越高景氣越熱',\n"
                                       '                '
                                       "source_note='9分藍燈→45分紅燈（FinMind／data.gov.tw／StockFeel）',\n"
                                       '            ), unsafe_allow_html=True)\n',
                                       "                principle='國發會 9 項指標合成的景氣對策信號分數(9~45),分數越高景氣越熱',\n"
                                       "                source_note='9分藍燈→45分紅燈（StockFeel+MacroMicro）',\n"
                                       '            ), unsafe_allow_html=True)\n'),),
 'src/ui/tabs/tab_edu.py': (('\n'
                             '#: ⓪ 資料來源地圖「📈 美國總經指標」列的備援鏈欄。\n'
                             '#: W-DATA-MACROMICRO-FAILCLOSED（2026-12）：MacroMicro 無權利證據，已自取數路徑移除 → 鏈尾不再列它。\n'
                             '#: 抽成模組常數，讓舊批次「整頁 golden」測試可暫時換回修前原文\n'
                             '#: （tests/test_w_mm_revert_chain.py::mm_restore_edu_text；⛔ 不是洗掉本批改動）。\n'
                             "_US_MACRO_FALLBACK_TEXT = 'FRED → DBnomics → ISM 官網'\n"
                             '\n'
                             '\n',
                             '\n\n'),
                            ("             'FRED 30min / 月後 ~13 天（CPI/NFP 有修正）',\n"
                             '             _US_MACRO_FALLBACK_TEXT),   # '
                             'W-DATA-MACROMICRO-FAILCLOSED：見模組常數註解\n'
                             "            ('📊 VIX / DXY / 銅', '🌍 總經',\n",
                             "             'FRED 30min / 月後 ~13 天（CPI/NFP 有修正）',\n"
                             "             'FRED → DBnomics → ISM 官網 → MacroMicro'),\n"
                             "            ('📊 VIX / DXY / 銅', '🌍 總經',\n"))}


#: `tab_edu._US_MACRO_FALLBACK_TEXT` 的修前原文（eda977a1 時是 `render_tab_edu` 內的字面值）。
_US_MACRO_FALLBACK_TEXT_PRE_MM = 'FRED → DBnomics → ISM 官網 → MacroMicro'


def mm_restore_edu_text(mp) -> None:
    """舊批次「舊 UI 教學頁整頁 golden」比對用：把本批改過的教學地圖「美國總經指標」備援鏈欄暫時換回修前原文（monkeypatch）。

    由 `tests/test_s4_revert_chain.py::s4_restore_edu_text` 開頭呼叫（有意識的接鏈）；現行內容由
    `test_tw_mm_edu_text_is_current` 釘住 —— 這裡只為了讓守「別的事」的舊 golden 照舊逐字比對，
    ⛔ 不是洗掉本批的改動，更不是讓該站重新成為取數來源（還原的只是**渲染文字**，不發任何請求）。
    """
    import src.ui.tabs.tab_edu as TE
    mp.setattr(TE, "_US_MACRO_FALLBACK_TEXT", _US_MACRO_FALLBACK_TEXT_PRE_MM)


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def mm_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回 W-DATA-MACROMICRO-FAILCLOSED 之前的寫法（無 pair 則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    rel = _rel(file_path)
    # 📌 DH-INTRADAY-BAR（2026-12；有意識的接鏈，⛔ 不是漏改）：台股盤中進行中日 K 棒不入 BIAS240／MA5 ⇒ 最新的那一批先換回
    #   （`intraday_revert_for` 只套一次；⛔ 不動本表與基底 sha）。
    from tests.test_intraday_bar_revert_chain import intraday_revert_for
    code = intraday_revert_for(rel, code)
    # 📌 W-TWII-CORRUPT-A（2026-12；有意識的接鏈，⛔ 不是漏改）：最新的那一批（TWII 壞檔狀態 read_status）先換回
    #   （`twii_corrupt_revert_for` 只套一次；⛔ 不動本表與 MM_BASE_SHA）。
    from tests.test_twii_corrupt_revert_chain import twii_corrupt_revert_for
    code = twii_corrupt_revert_for(rel, code)
    pairs = MM_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code          # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} W-MM 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_mm_revert_is_exact_base_source():
    assert set(MM_REVERT_PAIRS) == set(MM_BASE_SHA)
    for rel in sorted(MM_REVERT_PAIRS):
        code = mm_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == MM_BASE_SHA[rel], rel


def test_mm_revert_is_idempotent():
    for rel in sorted(MM_REVERT_PAIRS):
        once = mm_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert mm_revert_for(rel, once) == once, rel


def test_mm_link_is_reached_from_s4_head():
    """接鏈本身：`s4_revert_for`（舊頭節）必須先套本節，否則舊鏈對這些檔的基底 sha 會紅。"""
    from tests.test_s4_revert_chain import s4_revert_for
    for rel in sorted(MM_REVERT_PAIRS):
        code = (REPO / rel).read_text(encoding="utf-8")
        assert s4_revert_for(rel, code) == s4_revert_for(rel, mm_revert_for(rel, code)), rel


def test_mm_current_files_have_no_macromicro_request_path():
    """現行檔（非還原後）不得含 MacroMicro 的取數網址（只在現行檔判；還原後的舊檔當然含）。"""
    # 負控字串以片段拼接、不寫成完整字面量（CLAUDE.md §-2.A 第 8 款：負控串不落文件）
    host = "macro" + "micro" + "." + "me"
    for rel in sorted(MM_REVERT_PAIRS):
        assert host not in (REPO / rel).read_text(encoding="utf-8"), rel


def test_mm_edu_text_is_current():
    """現行教學地圖：美國總經備援鏈不再列 MacroMicro；且 restore helper 可逆（只換渲染文字）。"""
    import pytest
    import src.ui.tabs.tab_edu as TE
    assert TE._US_MACRO_FALLBACK_TEXT == 'FRED → DBnomics → ISM 官網'
    with pytest.MonkeyPatch.context() as mp:
        mm_restore_edu_text(mp)
        assert TE._US_MACRO_FALLBACK_TEXT == _US_MACRO_FALLBACK_TEXT_PRE_MM
    assert TE._US_MACRO_FALLBACK_TEXT == 'FRED → DBnomics → ISM 官網'


def test_mm_restore_helper_is_wired_into_s4_restore():
    """接鏈本身：`s4_restore_edu_text`（→ `dec074_restore_edu_text`）必須也換回本節的教學文字（否則舊整頁 golden 會紅）。"""
    import pytest
    import src.ui.tabs.tab_edu as TE
    from tests.test_s4_revert_chain import s4_restore_edu_text
    with pytest.MonkeyPatch.context() as mp:
        s4_restore_edu_text(mp)
        assert TE._US_MACRO_FALLBACK_TEXT == _US_MACRO_FALLBACK_TEXT_PRE_MM
    assert TE._US_MACRO_FALLBACK_TEXT != _US_MACRO_FALLBACK_TEXT_PRE_MM
