"""src/services/data_registry_scanner.py — DataRegistry 掃描寫入(P1-X v18.393 抽出)。

從 tab_macro inline 抽出(原 line 373-647,~275 LOC):
- 2 個 inner helper(_reg_add / _reg_missing)→ module-level helper
- 8 個讀資料 phase:
  1. 大盤/總經(INTL/TW/TECH MAP) — 固定清單,每筆 add 或 missing
  2. ADL 市場廣度 + 上漲/下跌家數 + AD累計值(4 細項)
  3. 三大法人 + 融資餘額(籌碼面)
  4. 旌旗指數 + TWII 乖離率(20/240)
  5. M1B/M2 + M1B-M2 資金缺口(月)
  6. 6 個宏觀指標(VIX/CPI/Fed/PMI/出口/NDC)
  7. 先行指標 5 個分組(三大法人現貨/外資期貨/PCR/成交量/未平倉)
  8. 個股 5 細項 + 比較排行 + ETF 2 細項(單一 / 組合;**回測已於 H1 移除**,
     見下方該處註解 —— ETF 回測功能 v18.265 已刪,登記它只會製造永久紅燈)

§8.2 L3 service:純 compute + 1 個 session_state write。
caller(tab_macro)注入 INTL/TW/TECH MAP 對齊 macro_registry_patch /
macro_fetch_orchestrator DI 風格,亦避測試環境 streamlit cache 牽連。
"""
from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

# v18.394 SSOT 修法:category 對齊 static DATA_REGISTRY 的 11 個 emoji label。
from shared.data_categories import (
    CAT_CHIPS, CAT_ETF, CAT_INTL, CAT_STOCK,
    CAT_TW_MACRO, CAT_TW_MARKET, CAT_US_MACRO,
)
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


def _reg_add(_reg_new: dict, _rname: str, _rdf: Any,
             category: str = CAT_TW_MARKET, frequency: str = 'daily') -> None:
    """提取最新時間戳後寫入 registry(不儲存 df 本體,僅保留元資料)。"""
    if not isinstance(_rdf, pd.DataFrame) or _rdf.empty:
        return
    _d = _rdf
    if isinstance(_d.index, pd.DatetimeIndex):
        _latest = _d.index.max()
    else:
        _dcol = None
        _date_fmt = None
        for _c in _d.columns:
            _cl = str(_c).lower()
            if _cl == '_date':
                _dcol = _c
                _date_fmt = '%Y%m%d'
                break
            if _cl in ('date', 'datetime', 'timestamp', '日期', 'quarter', 'period'):
                _dcol = _c
                break
        if _dcol:
            try:
                _s = _d[_dcol]
                if _date_fmt:
                    _s = pd.to_datetime(_s, format=_date_fmt, errors='coerce')
                else:
                    _s = pd.to_datetime(_s, errors='coerce')
                _latest = _s.max()
            except Exception:
                _latest = None
        else:
            _latest = None
    try:
        _ls = (pd.Timestamp(_latest).strftime('%Y-%m-%d')
               if _latest is not None and not pd.isna(_latest) else 'N/A')
    except Exception:
        _ls = 'N/A'
    _reg_new[_rname] = {
        'last_updated': _ls, 'rows': len(_d),
        'category': category, 'frequency': frequency,
    }


def _reg_missing(_reg_new: dict, _rname: str,
                 category: str = CAT_TW_MARKET, frequency: str = 'daily') -> None:
    _reg_new[_rname] = {
        'last_updated': 'N/A', 'rows': 0,
        'category': category, 'frequency': frequency, 'missing': True,
    }


def scan_and_write_data_registry(*, intl_map: dict, tw_map: dict, tech_map: dict) -> None:
    """掃所有已載入 DF + session_state,寫 `st.session_state['data_registry']`。

    args:
        intl_map / tw_map / tech_map: 國際 / 台股 / 科技指數 → ticker 對應表
                                       (caller 注入,L3 service DI 風格)

    讀(session_state):
        cl_data / m1b_m2_info / bias_info / jingqi_info / macro_info /
        li_latest / cl_ts / t2_data / t3_data /
        etf_single_data / etf_portfolio_data
        (H1 起**不再讀** etf_backtest_data —— 該 key 零寫入者,見下方註解)

    寫(session_state):
        data_registry: dict[name → {last_updated, rows, category, frequency, [missing]}]

    異常處理:整段 wrap try/except,失敗只 log,不 raise(對齊原 tab_macro 行為)。
    """
    try:
        _reg_new: dict = {}

        # ── 大盤/總經:國際、台股、科技指數(日更新,固定清單確保永遠顯示)──
        # v18.394 SSOT:INTL → 🌐 國際金融 / TW_MAP → 🇹🇼 台股大盤 /
        #              TECH_MAP → 🌐 國際金融(對齊 static DATA_REGISTRY)
        # C1-F v18.292:整個 registry 區塊 10 處 session_state.get 收斂成 1 處 SectionInputs
        from src.services import load_section_inputs as _load_si_reg
        _reg_inp = _load_si_reg(st.session_state)
        _cl_reg = _reg_inp.cl_data or {}
        _intl_d = _cl_reg.get('intl') or {}
        for _rn in intl_map:
            _rdf = _intl_d.get(_rn)
            if isinstance(_rdf, pd.DataFrame) and not _rdf.empty:
                _reg_add(_reg_new, _rn, _rdf, category=CAT_INTL, frequency='daily')
            else:
                _reg_missing(_reg_new, _rn, category=CAT_INTL, frequency='daily')
        _tw_d = _cl_reg.get('tw') or {}
        for _rn in tw_map:
            _rdf = _tw_d.get(_rn)
            if isinstance(_rdf, pd.DataFrame) and not _rdf.empty:
                _reg_add(_reg_new, _rn, _rdf, category=CAT_TW_MARKET, frequency='daily')
            else:
                _reg_missing(_reg_new, _rn, category=CAT_TW_MARKET, frequency='daily')
        _tech_d = _cl_reg.get('tech') or {}
        for _rn in tech_map:
            _rdf = _tech_d.get(_rn)
            if isinstance(_rdf, pd.DataFrame) and not _rdf.empty:
                _reg_add(_reg_new, _rn, _rdf, category=CAT_INTL, frequency='daily')
            else:
                _reg_missing(_reg_new, _rn, category=CAT_INTL, frequency='daily')

        # ── ADL 市場廣度 + 拆 3 細項 → 🇹🇼 台股大盤 ──────────
        _adl_reg = _cl_reg.get('adl')
        if isinstance(_adl_reg, pd.DataFrame) and not _adl_reg.empty:
            _reg_add(_reg_new, 'ADL 市場廣度', _adl_reg, category=CAT_TW_MARKET, frequency='daily')
            _adl_date_col = '_date' if '_date' in _adl_reg.columns else (
                'date' if 'date' in _adl_reg.columns else None)
            for _acname, _acol in [('上漲股票家數', 'up'), ('下跌股票家數', 'down'),
                                   ('ADL 累計廣度值', 'adl')]:
                if _acol in _adl_reg.columns:
                    _acsub = _adl_reg[[c for c in [_adl_date_col, _acol] if c]].copy()
                    _reg_add(_reg_new, _acname, _acsub, category=CAT_TW_MARKET, frequency='daily')
                else:
                    _reg_missing(_reg_new, _acname, category=CAT_TW_MARKET, frequency='daily')
        else:
            _reg_missing(_reg_new, 'ADL 市場廣度', category=CAT_TW_MARKET, frequency='daily')
            for _acname0 in ('上漲股票家數', '下跌股票家數', 'ADL 累計廣度值'):
                _reg_missing(_reg_new, _acname0, category=CAT_TW_MARKET, frequency='daily')

        # ── 三大法人 + 融資餘額 → 💰 籌碼 ──────────────────
        _cl_inst_reg = _cl_reg.get('inst') or (_reg_inp.last_inst or {})
        _inst_date_reg = (_cl_reg.get('inst_date') or _reg_inp.last_inst_date)
        try:
            _inst_ds = str(_inst_date_reg)[:10] if _inst_date_reg else 'N/A'
        except Exception:
            _inst_ds = 'N/A'
        for _ik, _iname in [('外資及陸資', '三大法人 外資買賣超'),
                            ('投信',       '三大法人 投信買賣超'),
                            ('自營商',     '三大法人 自營商買賣超')]:
            if _cl_inst_reg.get(_ik) is not None:
                _reg_new[_iname] = {'last_updated': _inst_ds, 'rows': 1,
                                    'category': CAT_CHIPS, 'frequency': 'daily'}
            else:
                _reg_missing(_reg_new, _iname, category=CAT_CHIPS, frequency='daily')
        _margin_reg2 = _cl_reg.get('margin') or _reg_inp.last_margin
        if _margin_reg2:
            _reg_new['融資餘額（台股）'] = {'last_updated': _inst_ds, 'rows': 1,
                                       'category': CAT_CHIPS, 'frequency': 'daily'}
        else:
            _reg_missing(_reg_new, '融資餘額（台股）', category=CAT_CHIPS, frequency='daily')

        # ── 旌旗指數 + 乖離率 → 🇹🇼 台股大盤 ──────────────
        _cl_ts_proxy = _reg_inp.cl_ts
        try:
            import re as _re_ts_reg
            _m_ts = _re_ts_reg.search(r'(\d{4}-\d{2}-\d{2})', _cl_ts_proxy)
            _proxy_date = _m_ts.group(1) if _m_ts else 'N/A'
        except Exception:
            _proxy_date = 'N/A'
        _jq_reg3 = _reg_inp.jingqi_info or {}
        if _jq_reg3.get('avg') is not None:
            _reg_new['旌旗指數（上漲佔比）'] = {'last_updated': _proxy_date, 'rows': 1,
                                          'category': CAT_TW_MARKET, 'frequency': 'daily'}
        else:
            _reg_missing(_reg_new, '旌旗指數（上漲佔比）', category=CAT_TW_MARKET, frequency='daily')
        _bias_reg3 = _reg_inp.bias_info or {}
        for _bk, _bn in [('bias_240', 'TWII 年線乖離率'), ('bias_20', 'TWII 月線乖離率')]:
            if _bias_reg3.get(_bk) is not None:
                _reg_new[_bn] = {'last_updated': _proxy_date, 'rows': 1,
                                 'category': CAT_TW_MARKET, 'frequency': 'daily'}
            else:
                _reg_missing(_reg_new, _bn, category=CAT_TW_MARKET, frequency='daily')

        # ── M1B / M2 貨幣資金 → 🇹🇼 台灣總經 ─────────────
        _m1b_reg3 = _reg_inp.m1b_m2_info or {}
        for _mk, _mn in [('m1b_yoy', 'M1B 資金活水年增率'), ('m2_yoy', 'M2 廣義貨幣年增率')]:
            if _m1b_reg3.get(_mk) is not None:
                _reg_new[_mn] = {'last_updated': _proxy_date, 'rows': 1,
                                 'category': CAT_TW_MACRO, 'frequency': 'monthly'}
            else:
                _reg_missing(_reg_new, _mn, category=CAT_TW_MACRO, frequency='monthly')
        if _m1b_reg3.get('m1b_yoy') is not None and _m1b_reg3.get('m2_yoy') is not None:
            _reg_new['M1B-M2 資金缺口'] = {'last_updated': _proxy_date, 'rows': 1,
                                       'category': CAT_TW_MACRO, 'frequency': 'monthly'}
        else:
            _reg_missing(_reg_new, 'M1B-M2 資金缺口', category=CAT_TW_MACRO, frequency='monthly')

        # ── 宏觀指標:VIX → 🌐 國際金融 / CPI+Fed → 🌍 美國總經 /
        #              PMI+出口+NDC → 🇹🇼 台灣總經 ─────────
        _macro_reg3 = _reg_inp.macro_info or {}
        _macro_cat_map = {
            'vix':         (CAT_INTL,     'VIX 波動率指數',           'daily'),
            'us_core_cpi': (CAT_US_MACRO, '美國核心CPI年增率',         'monthly'),
            'fed_funds':   (CAT_US_MACRO, '美國 Fed Funds Rate',       'monthly'),
            'ism_pmi':     (CAT_TW_MACRO, '🇹🇼 台灣 PMI 製造業指數',  'monthly'),
            'tw_export':   (CAT_TW_MACRO, '台灣出口年增率',             'monthly'),
            'ndc_signal':  (CAT_TW_MACRO, '景氣先行指標（NDC）',        'monthly'),
        }
        for _mkey, (_mcat, _mname, _mfreq) in _macro_cat_map.items():
            _msub = _macro_reg3.get(_mkey)
            if _msub:
                if isinstance(_msub, dict):
                    _raw_d = (_msub.get('date') or _msub.get('period')
                              or (_msub.get('dates') or [''])[-1] or _proxy_date)
                    _mdate = str(_raw_d)[:10]
                else:
                    _mdate = _proxy_date
                _reg_new[_mname] = {'last_updated': _mdate, 'rows': 1,
                                    'category': _mcat, 'frequency': _mfreq}
            else:
                _reg_missing(_reg_new, _mname, category=_mcat, frequency=_mfreq)

        # ── 先行指標:5 細項 → 💰 籌碼 ─────────────────────
        _li_reg = _reg_inp.li_latest
        _li_groups = {
            '[先行指標] 三大法人現貨':    ['外資', '投信', '自營'],
            '[先行指標] 外資期貨留倉':    ['外資大小'],
            '[先行指標] 選擇權PCR':       ['選PCR', '外(選)'],
            '[先行指標] 成交量（TWSE）':  ['成交量'],
            '[先行指標] 未平倉/韭菜指數': ['前五大留倉', '前十大留倉', '未平倉口數', '韭菜指數'],
        }
        if isinstance(_li_reg, pd.DataFrame) and not _li_reg.empty:
            _li_date_cols = [c for c in ['_date'] if c in _li_reg.columns]
            for _grp, _cols in _li_groups.items():
                _vcols = [c for c in _cols if c in _li_reg.columns]
                if not _vcols:
                    _reg_missing(_reg_new, _grp, category=CAT_CHIPS, frequency='daily')
                    continue
                _sub = _li_reg[_li_date_cols + _vcols].copy()
                _mask = _sub[_vcols].apply(
                    lambda s: s.notna() & (s.astype(str).str.strip() != '-')
                ).any(axis=1)
                _sub = _sub[_mask]
                if not _sub.empty:
                    _reg_add(_reg_new, _grp, _sub, category=CAT_CHIPS, frequency='daily')
                else:
                    _reg_missing(_reg_new, _grp, category=CAT_CHIPS, frequency='daily')
        else:
            for _grp in _li_groups:
                _reg_missing(_reg_new, _grp, category=CAT_CHIPS, frequency='daily')

        # ── 個股細項 → 🏢 個股財報 ──────────────────────
        _t2d_reg = st.session_state.get('t2_data')
        if _t2d_reg:
            _s2r = _t2d_reg.get('sid', '')
            _n2r = (_t2d_reg.get('name') or _s2r) or _s2r
            _pfx = f'[個股] {_s2r} {_n2r}'
            _lbl_freq = {
                '價格走勢': 'daily', '月營收': 'monthly',
                '季財報': 'quarterly', '現金流量': 'quarterly', '資產負債': 'quarterly'
            }
            for _lbl, _key in [('價格走勢','df'),('月營收','rev'),
                               ('季財報','qtr'),('現金流量','cl'),('資產負債','cx')]:
                _sub = _t2d_reg.get(_key)
                _rname = f'{_pfx} | {_lbl}'
                _f = _lbl_freq[_lbl]
                if isinstance(_sub, pd.DataFrame) and not _sub.empty:
                    _reg_add(_reg_new, _rname, _sub, category=CAT_STOCK, frequency=_f)
                else:
                    _reg_missing(_reg_new, _rname, category=CAT_STOCK, frequency=_f)
        else:
            _pfx0 = '[個股] — 尚未搜尋'
            for _lbl0, _f0 in [('價格走勢','daily'),('月營收','monthly'),
                               ('季財報','quarterly'),('現金流量','quarterly'),('資產負債','quarterly')]:
                _reg_missing(_reg_new, f'{_pfx0} | {_lbl0}', category=CAT_STOCK, frequency=_f0)

        # ── 比較排行 → 🏢 個股財報 ──────────────────────
        _t3d_reg = st.session_state.get('t3_data')
        if _t3d_reg and _t3d_reg.get('results'):
            _reg_new['[比較] 多股比較排行'] = {
                'last_updated': 'N/A', 'rows': len(_t3d_reg['results']),
                'category': CAT_STOCK, 'frequency': 'daily',
            }
        else:
            _reg_missing(_reg_new, '[比較] 多股比較排行', category=CAT_STOCK, frequency='daily')

        # ── ETF 細項 → 🏦 ETF / 基金 ────────────────────
        _etf1_reg = st.session_state.get('etf_single_data') or {}
        _etf_pdf  = _etf1_reg.get('price_df')
        _etf_tk   = _etf1_reg.get('ticker', '')
        _etf_nm   = _etf1_reg.get('name', '')
        _etf_pfx  = f'[ETF] {_etf_tk} {_etf_nm}'.strip() if _etf_tk else '[ETF] — 尚未搜尋'
        if isinstance(_etf_pdf, pd.DataFrame) and not _etf_pdf.empty:
            _reg_add(_reg_new, f'{_etf_pfx} | 價格走勢', _etf_pdf, category=CAT_ETF, frequency='daily')
        else:
            _reg_missing(_reg_new, f'{_etf_pfx} | 價格走勢', category=CAT_ETF, frequency='daily')
        if _etf1_reg.get('cur_yield') is not None:
            _reg_new[f'{_etf_pfx} | 殖利率與技術分析'] = {
                'last_updated': 'N/A', 'rows': 1, 'category': CAT_ETF, 'frequency': 'daily',
            }
        else:
            _reg_missing(_reg_new, f'{_etf_pfx} | 殖利率與技術分析', category=CAT_ETF, frequency='daily')
        _etf2_reg = st.session_state.get('etf_portfolio_data') or {}
        if _etf2_reg.get('rows'):
            _etf2n = len(_etf2_reg['rows'])
            _reg_new[f'[ETF組合] 再平衡分析（{_etf2n}檔）'] = {
                'last_updated': 'N/A', 'rows': _etf2n, 'category': CAT_ETF, 'frequency': 'daily',
            }
        else:
            _reg_missing(_reg_new, '[ETF組合] 再平衡分析', category=CAT_ETF, frequency='daily')
        # H1:原本這裡還登錄「[ETF回測] 回測績效」。**該功能已不存在** ——
        # ETF 回測分頁 v18.265 隨 `etf_tab_backtest.py` / `backtest_engine.py`
        # 整批刪除,`etf_backtest_data` 全 repo **只有讀者、零寫入者**
        # (由 `tests/test_b6a_edu_doc_parity.py` 的無寫入者守衛釘住)。
        # 於是 `_etf3_reg.get('cagr')` 恆為 None → 這一列在「🔍 資料診斷」頁
        # **永遠是紅燈「缺」**。一個永遠觸發的警告等於沒有警告,而且它會把整頁的
        # 紅燈數灌水、拉低其他真紅燈的可信度(與 G2/G3 修掉的月頻/季頻假紅同型)。
        # 修法是**拿掉登記**而不是標豁免:功能不存在就不該出現在資料源清單裡。

        # ── B5 v19.75(review 監控盲區收斂):籌碼集中度 / 股本 / 5年現金流量比率 ──
        # 原三源抓壞時診斷 Tab 不會亮紅(未登錄 registry)。producer 端只 stash 元資料
        # (chip_radar / tab_stock),本段統一登錄;只在 user 查過該股後登錄(避免固定清單膨脹)。

        # 籌碼集中度(TDCC 集保股權分散,週五更 → weekly 門檻 7/30 日)
        _cc_meta = st.session_state.get('chip_conc_meta') or {}
        if _cc_meta.get('sid'):
            _cc_name = f"[個股] {_cc_meta['sid']} | 籌碼集中度"
            if _cc_meta.get('rows'):
                _reg_new[_cc_name] = {
                    'last_updated': _cc_meta.get('last_date', 'N/A'),
                    'rows': _cc_meta['rows'],
                    'category': CAT_CHIPS, 'frequency': 'weekly',
                }
            else:
                _reg_missing(_reg_new, _cc_name, category=CAT_CHIPS, frequency='weekly')

        # 股本(FinMind BalanceSheet 最新季 → quarterly;fetcher 失敗回 0.0 → missing)
        _xm_meta = st.session_state.get('t2_xsec_meta') or {}
        if _xm_meta.get('sid'):
            _cap_name = f"[個股] {_xm_meta['sid']} | 股本"
            if (_xm_meta.get('capital') or 0) > 0:
                _reg_new[_cap_name] = {
                    'last_updated': 'N/A', 'rows': 1,
                    'category': CAT_STOCK, 'frequency': 'quarterly',
                }
            else:
                _reg_missing(_reg_new, _cap_name, category=CAT_STOCK, frequency='quarterly')

        # 5年現金流量允當比率(FinMind 年報 → yearly;讀財報健檢既有 _fin_raw_{sid} stash,
        # 無新 producer;僅健檢跑過該股才登錄)
        _t2_sid_b5 = (st.session_state.get('t2_data') or {}).get('sid', '')
        if _t2_sid_b5:
            _fr_b5 = st.session_state.get(f'_fin_raw_{_t2_sid_b5}') or {}
            _b5 = _fr_b5.get('b_item_5y') or {}
            if _fr_b5:
                _b5_name = f'[個股] {_t2_sid_b5} | 5年現金流量允當比率'
                if _b5.get('status') == 'ok':
                    _reg_new[_b5_name] = {
                        'last_updated': 'N/A', 'rows': int(_b5.get('years') or 1),
                        'category': CAT_STOCK, 'frequency': 'yearly',
                    }
                else:
                    _reg_missing(_reg_new, _b5_name, category=CAT_STOCK, frequency='yearly')

        st.session_state['data_registry'] = _reg_new
        print(f'[DataRegistry] 已登錄 {len(_reg_new)} 個資料源，類別標籤已寫入')
    except Exception as _re:
        print(f'[DataRegistry] 建立失敗: {scrub_secrets(str(_re))}')
