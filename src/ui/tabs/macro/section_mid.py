"""src/ui/tabs/macro/section_mid.py — Section 4(§八)總經拼圖 v4.0(F-7.1 B-4 抽出)。

📈 中期｜🌐 總經拼圖 v4.0(景氣位階 × 前瞻需求 × 全球風險)

closure params(explicit pass):
- _load_heavy: bool  rendering control flag
- intl_s, tech_s, tw_s: dict  各市場 calc_stats 結果
"""
from __future__ import annotations

import numpy as np
import streamlit as st
from shared.secret_scrub import scrub_secrets  # SEC-3：例外原文上畫面前先洗金鑰／識別碼／路徑（反引號內，不跳脫）

from shared.colors import TRAFFIC_GREEN, TRAFFIC_RED, TRAFFIC_YELLOW  # noqa: F401
from shared.macro_provenance import m1b_m2_proxy_badge  # DL-f1-s5：M1B/M2 代理註記（L0 SSOT）
from shared.macro_provenance import m1b_m2_for_scoring  # DL-f1-s17：代理值不計分（L0 SSOT）
from src.ui.render.macro_ui_components import section_header
# v19.174 去識別化：改用策略代號常數 + 新函式名 strategy_conclusion（原 teacher_conclusion）
from src.ui.render.ui_widgets import (
    STRATEGY_TECHNICAL,
    STRATEGY_VALUATION,
    cond_badge,
    kpi,
    strategy_conclusion,
)
from src.ui.tabs.macro.helpers import add_danger_hlines  # noqa: F401
# DL-f1-s16（§1）：M1B／M2 年增率「可用」＝有限數值 —— 沿用 #746 同一個函式，不另寫一份。
from src.ui.tabs.macro.section_long import _finite_yoy
# v19.175 P0:`cl_data['inst']` 型別收斂 SSOT(L5 → L2,合法下行依賴)
# I2(2026-08-10):`bias_240` 估算揭露文案 SSOT(同上,L5 → L2)。
from src.compute.macro import bias_estimated_note as _bias_est_note
from src.compute.macro import coerce_inst_dict
from shared.inst_net import is_net_observed  # 批 Z33：外資淨額未觀測（L1 預填／L3 補零推出）不當真值
from src.data.macro import check_macro_alerts, fetch_macro_snapshot
from src.ui.render.macro_ui_components import render_macro_alerts  # v19.159:render 歸位 L4

# 批 Z7（C7-n7，§3.3）：「VIX 數值異常」門檻 —— 原為下方結論段 `_vix_now8 > 100` 的字面值，抽成本檔常數，
#   值未動。VIX 高於本值時：結論段照舊印「❌ VIX 數值異常…結論暫不顯示」（原句不動），且 KPI 卡、
#   基本面否決檢查一併當缺值（見 `_vix_sane8`），同一頁不再一邊說「數值異常」、一邊照判「恐慌衝頂，強制空手」。
_VIX_ABNORMAL_ABOVE = 100


def render_section_mid(_load_heavy: bool, intl_s: dict, tech_s: dict, tw_s: dict) -> None:
    """渲染中期桶(§八 總經拼圖 v4.0,原 tab_macro line 2975-3411)。"""
    # ══════════════════════════════════════════════════════════════
    # SECTION 八: 總經拼圖 v4.0 (景氣位階 × 前瞻需求 × 全球風險)
    # ══════════════════════════════════════════════════════════════
    st.markdown(section_header('八','📈 中期｜🌐 總經拼圖 v4.0（景氣位階 × 前瞻需求 × 全球風險）','🌐'),unsafe_allow_html=True)
    
    # ── 🔰 故事化白話解讀（純疊加；解釋三塊拼圖如何「合在一起看」，非重複各 KPI 副標）──
    with st.expander('🔰 這張「總經拼圖」在拼什麼？三塊怎麼一起看？'):
        st.markdown('''這一區把三種「大環境訊號」拼起來，判斷台股的外部是順風還是逆風：
    
    1. **景氣位階（現在冷熱）** — NDC 景氣燈號：藍燈=景氣冷（衰退）、綠燈=穩定、紅燈=過熱，分數越高景氣越熱。
    2. **前瞻需求（未來動能）** — 台灣出口 YoY、台灣 PMI，領先實際營收約 1~2 個月；PMI 以 **50 為榮枯線**（>50 擴張、<50 收縮）。
    3. **全球風險（外部壓力）** — 美國核心 CPI、VIX、美債殖利率、美元指數；通膨高或恐慌高 → 外資容易從台股提款。
    
    **怎麼合著看？**
    - 三塊都偏多（景氣穩+訂單成長+風險低）→ 基本面順風，可較積極。
    - 互相打架（如景氣熱但 PMI 轉弱、出口成長但 CPI 飆高）→ 留意背離，降低部位。
    - 多塊轉空 → 基本面逆風，優先保留現金。
    
    > 💡 這區看的是「中長期基本面」，和最上方的紅綠燈（偏即時多空）互相搭配，不是互相取代。''')
    
    st.divider()
    
    # ── 總經自動警示看板（VIX / CPI / 10Y / DXY / PCR）────────
    if _load_heavy:
        _ma_snap   = fetch_macro_snapshot(
            session_macro=st.session_state.get('macro_info'),
            session_li=st.session_state.get('li_latest'),
            session_m1b2=st.session_state.get('m1b_m2_info'),
        )
        _ma_alerts = check_macro_alerts(_ma_snap)
        st.session_state['macro_alerts'] = _ma_alerts   # 供 Section 九/十共用
        st.session_state['ma_snap']      = _ma_snap     # 供 tab_stock AI Prompt 引用 VIX/CPI/US10Y/DXY
        render_macro_alerts(_ma_alerts)
    else:
        st.info('📡 點擊「🚀 一鍵更新全部數據」載入總經警示看板')
    
    _macro_info = st.session_state.get('macro_info') or {}
    _m8_ndc   = _macro_info.get('ndc_signal')
    _m8_exp   = _macro_info.get('tw_export')
    _m8_pmi   = _macro_info.get('ism_pmi')
    _m8_cpi   = _macro_info.get('us_core_cpi')
    # v18.169: 「CPI×Fed 雙頂回落」配對指標
    # (v19.173 正名:原稱「MK 黃金拐點」,易被誤讀為 Mann-Kendall 檢定)
    _m8_fed   = _macro_info.get('fed_funds')
    _m8_vix   = _macro_info.get('vix')
    
    # ── Row 1: NDC燈號 | 台灣出口YoY | 🇹🇼 台灣 PMI ──────────
    # v19.109(第 5 步試點):5 卡改統一指標卡(燈號+俗名+原理+燈義 固定版位)。
    # band 表收 shared/signal_thresholds SSOT(原 inline 38/32/23/17、0/-5、
    # 50/47、3.5/2.5、5/3 全收斂)→ 判定與燈義/門檻帶文字同源不漂移(§3.3)。
    from shared.signal_thresholds import (
        FED_FUNDS_RATE_BANDS, NDC_SIGNAL_BANDS, TW_EXPORT_YOY_BANDS,
        TW_PMI_CARD_BANDS, US_CORE_CPI_YOY_BANDS,
    )
    from src.ui.render.macro_ui_components import (
        resolve_band, unified_indicator_card, unified_indicator_card_pending,
    )
    _s8c1 = st.columns(3)

    # M2N-f1（§1 不捏值）：以下 KPI 卡原以 `.get(key, 0／50)` 取值 —— dict 在、值缺時
    # 印成「0 分」「+0.0%」「50.0」並給燈色。改用 `_finite_yoy`（缺鍵／None／NaN／±inf／
    # 非數值一律算缺）判定，缺值走各卡**既有**的「待取得」灰卡（`unified_indicator_card_pending`
    # ／`kpi('…','待取得',…)`），不新增文案；有值時取到的是同一個物件，輸出逐字不變。
    _sc8_v = _finite_yoy(_m8_ndc, 'score')
    _ey8_v = _finite_yoy(_m8_exp, 'yoy')
    _pv8_v = _finite_yoy(_m8_pmi, 'value')
    _cy8_v = _finite_yoy(_m8_cpi, 'yoy')
    _fc8_v = _finite_yoy(_m8_fed, 'current')
    # 📌 批 Z3 驗收阻擋 3-3（延伸）：numpy bool 與複數先排除、不交給 `_finite_yoy` —— 它只排除
    #   Python bool：np.True_ 會被當成 VIX 1.0；numpy complex 會在 `math.isfinite` 發 ComplexWarning、
    #   丟掉虛部後當實數放行（與總管對 bool「有值但無效」、對非實數「不是有限正實數」的認定一致）。
    _vix_cur8_raw = _m8_vix.get('current') if isinstance(_m8_vix, dict) else None
    _vcur8_v = (None if isinstance(_vix_cur8_raw, (np.bool_, complex, np.complexfloating))
                else _finite_yoy(_m8_vix, 'current'))
    # 批 Z3（V1-n2，§1）：VIX ≤ 0 定義上不可能（恐慌指數恆為正）—— `_finite_yoy` 只擋非有限，
    #   實跑 −5 印「✅ 市場平靜」「VIX -5.0 < 20（平靜期）🟢」「A VIX=-5.0<20 ✅」、否決權收到 −5。
    #   在 §八 自己取 VIX 的這一處（`_vcur8_v`）視同非有限值 ⇒ 由它取值的 KPI 卡（「待取得」）、
    #   基本面否決檢查（列「VIX待取得」）、§八 否決權那句、三環「A VIX未知」、apply_vix_veto(None)
    #   走 #781 既有缺值路徑。
    #   ⚠️ 範圍更正（驗收）：原註「本檔取 VIX 的單一入口 ⇒ 下游全走」說得過寬 —— 本頁另有兩處自行讀
    #   VIX、不經此處，也不在上述清單內：
    #   (1) §三 `section_chips.read_v4_macro_veto()`：下方跨區揭露框照舊用它的結果，如實列出 §三 那盞燈
    #       的實際狀態與它看的 VIX（總管改判，理由見該處註解）；§三 收下無效 VIX（≤ 0、數字字串、bool…）
    #       屬 section_chips、不在本批範圍，總管另登記為新項。
    #   (2) 頂部總經警示看板（L1 `check_macro_alerts`，只在正式載入時出現；驗收組實測 VIX ≤ 0／NaN／−inf
    #       仍給 🟢 —— 屬 L1、不在本批，總管另登記為已知限制）。
    #   ⛔ 共用的 `_finite_yoy` 不動；VIX > 0 時同一物件，輸出不變。
    #   📌 驗收阻擋 3-3：下限用一般比較（`<= 0`），numpy 整數／浮點、Decimal、Fraction、np.False_
    #   一律適用（不得只認 Python int／float）。
    if _vcur8_v is not None and _vcur8_v <= 0:
        _vcur8_v = None
    # 批 Z3（V1-n5）：VIX「有值但無效」≠「載入中」—— 值明明到了，說「數據載入中」是假的。
    #   §八 否決權那句只在此時於子句界純刪「VIX 數據載入中，」（⛔ 不新增字）。
    #   界定（驗收阻擋 3-8，總管確認）：只有 `current` 為 None 或缺鍵＝真的沒值（原句一字不變）；
    #   pd.NA、pd.NaT、''、'N/A'、bool、list、非有限、≤ 0 等一律算「有值但無效」。
    #   VIX 節點本身不是 dict（例 'x'、5）讀不到 `current` 鍵，比照缺鍵（批 V2 V1-n4 測試釘原句）。
    _vix_bad8 = (isinstance(_m8_vix, dict) and _m8_vix.get('current') is not None
                 and _vcur8_v is None)
    # 批 Z7（C7-n7）：VIX > `_VIX_ABNORMAL_ABOVE` 時，下方結論段說「❌ VIX 數值異常…結論暫不顯示」，
    #   同頁 KPI 卡標題卻照判「🚨 恐慌衝頂，強制空手」、否決清單照列「VIX=150.0 ≥ 30…強制空手！」（自相矛盾）。
    #   KPI 卡與基本面否決檢查（清單、可評估、缺項）改讀 `_vix_sane8`：高於門檻 → 當缺值 ⇒ 走既有
    #   「待取得」卡／「VIX待取得，未納入任何判斷」；結論段仍讀 `_vcur8_v`（原句不動）。
    #   比較取 float(…)，與結論段 `_vix_now8 = float(_vcur8_v)` 同一個數（Decimal 等型別兩處不會分歧）。
    #   ⛔ `_vcur8_v` 的取值規則不動（批 Z3 定案）；門檻以下（含恰 100）是同一個物件，輸出不變。
    _vix_sane8 = (None if (_vcur8_v is not None and float(_vcur8_v) > _VIX_ABNORMAL_ABOVE)
                  else _vcur8_v)

    with _s8c1[0]:
        if _m8_ndc and _sc8_v is not None:
            _sc8 = float(_sc8_v)
            st.markdown(unified_indicator_card(
                title='NDC 景氣燈號', nickname='台灣景氣紅綠燈',
                value_str=f'{_sc8:.0f} 分',
                band=resolve_band(_sc8, NDC_SIGNAL_BANDS), bands=NDC_SIGNAL_BANDS,
                principle='國發會 9 項指標合成的景氣對策信號分數(9~45),分數越高景氣越熱',
                unit='分', date=_m8_ndc.get('date', ''),
            ), unsafe_allow_html=True)
        else:
            st.markdown(unified_indicator_card_pending(
                title='NDC 景氣燈號', nickname='台灣景氣紅綠燈',
                principle='國發會 9 項指標合成的景氣對策信號分數(9~45),分數越高景氣越熱',
                source_note='9分藍燈→45分紅燈（FinMind／data.gov.tw／StockFeel）',
            ), unsafe_allow_html=True)

    with _s8c1[1]:
        # v19.85 正名:本卡資料鍵 tw_export = 海關出口年增率(財政部),非經濟部外銷訂單。
        if _m8_exp and _ey8_v is not None:
            _ey8 = _ey8_v
            st.markdown(unified_indicator_card(
                title='台灣出口 YoY', nickname='外需動能溫度計',
                value_str=f'{_ey8:+.1f}%',
                band=resolve_band(_ey8, TW_EXPORT_YOY_BANDS), bands=TW_EXPORT_YOY_BANDS,
                principle='財政部海關出口金額年增率,領先上市公司營收約 1~2 個月',
                unit='%',
            ), unsafe_allow_html=True)
        else:
            st.markdown(unified_indicator_card_pending(
                title='台灣出口 YoY', nickname='外需動能溫度計',
                principle='財政部海關出口金額年增率,領先上市公司營收約 1~2 個月',
                source_note='海關出口年增率（財政部）',
            ), unsafe_allow_html=True)

    with _s8c1[2]:
        if _m8_pmi and _pv8_v is not None:
            _pv8 = _pv8_v
            st.markdown(unified_indicator_card(
                title='🇹🇼 台灣 PMI', nickname='製造業景氣問卷',
                value_str=f'{_pv8:.1f}',
                band=resolve_band(_pv8, TW_PMI_CARD_BANDS), bands=TW_PMI_CARD_BANDS,
                principle='CIER 製造業採購經理人調查,50 為榮枯分水嶺(>50 擴張、<50 收縮)',
                date=_m8_pmi.get('date', ''),
            ), unsafe_allow_html=True)
        else:
            st.markdown(unified_indicator_card_pending(
                title='🇹🇼 台灣 PMI', nickname='製造業景氣問卷',
                principle='CIER 製造業採購經理人調查,50 為榮枯分水嶺(>50 擴張、<50 收縮)',
                source_note='50為榮枯線（CIER 中華經濟研究院）',
            ), unsafe_allow_html=True)

    # ── Row 2: 美國核心CPI | Fed Funds Rate | VIX 時間序列圖 ──────
    # v18.169：CPI + Fed Funds 並排呈現「CPI×Fed 雙頂回落」配對指標
    # v19.173 正名:原稱「MK 黃金拐點」,但本規則只是「CPI 與 Fed 同步月降」的
    # 兩點差分(macro_helpers.detect_cpi_fed_double_top),與 Mann-Kendall 無關。
    # 真 Mann-Kendall 見 `shared/mk_test.py`。
    _s8c2 = st.columns([1, 1, 2])

    with _s8c2[0]:
        if _m8_cpi and _cy8_v is not None:
            _cy8 = _cy8_v
            _cpv8 = _finite_yoy(_m8_cpi, 'prev_yoy')  # v18.169（M2N-f1：NaN／±inf 上月值 → 不印趨勢）
            _ctrend = ''
            if _cpv8 is not None:
                _cdelta = _cy8 - _cpv8
                _ctrend = (f"上月 {_cpv8:+.2f}% ({'↓' if _cdelta<-0.05 else ('↑' if _cdelta>0.05 else '→')}"
                           f"{abs(_cdelta):.2f})")
            st.markdown(unified_indicator_card(
                title='美國核心CPI YoY', nickname='美國通膨體溫計',
                value_str=f'{_cy8:+.2f}%',
                band=resolve_band(_cy8, US_CORE_CPI_YOY_BANDS), bands=US_CORE_CPI_YOY_BANDS,
                principle='剔除食品能源的美國核心通膨年增率,Fed 目標 2%',
                unit='%', date=_m8_cpi.get('date', ''), extra=_ctrend,
            ), unsafe_allow_html=True)
            # F1 v19.184 §3.3：`3.5` 原為手抄，改吃**上面那張卡用的同一組帶**
            #   (`US_CORE_CPI_YOY_BANDS` 的 red 線)。刻意不用五桶 `us_core_cpi.yellow`
            #   —— 兩者目前同為 3.5 但語意不同（一個是本卡的紅帶起點，一個是五桶黃線），
            #   同數字不同義若耦合，日後只調一邊就會讓這句話跟卡片顏色對不上。
            # ⚠️ 「Fed 目標值 = 2%」是 Fed 官方通膨目標（外部事實，非本系統門檻）→ C 類，維持字面。
            _cpi_red_band = next((b[0] for b in US_CORE_CPI_YOY_BANDS if b[1] == 'red'), None)
            st.caption('💡 Fed 目標值 = 2%。'
                       + (f'CPI > {_cpi_red_band:g}% 時升息預期升高，外資易從台股提款。'
                          if _cpi_red_band is not None
                          else 'CPI 紅帶門檻讀取失敗（US_CORE_CPI_YOY_BANDS 缺 red 帶）。'))
        else:
            st.markdown(unified_indicator_card_pending(
                title='美國核心CPI YoY', nickname='美國通膨體溫計',
                principle='剔除食品能源的美國核心通膨年增率,Fed 目標 2%',
                source_note='Fed 目標值 = 2%',
            ), unsafe_allow_html=True)

    with _s8c2[1]:
        # v18.169：美國 Fed Funds Rate（CPI 配對 → 「CPI×Fed 雙頂回落」判讀）
        # v19.173 正名:原稱「MK 黃金拐點」(非 Mann-Kendall,見上方 Row 2 註解)。
        if _m8_fed and _fc8_v is not None:
            _fc = _fc8_v
            # M2N-f1：上月值缺 → 不印趨勢（同 CPI 卡 `prev_yoy` 缺時的既有作法），⛔ 不捏「上月 0.00%」。
            _fp = _finite_yoy(_m8_fed, 'prev')
            _ftrend = ''
            if _fp is not None:
                _fdelta = _fc - _fp
                _farrow = '↓' if _fdelta < -0.05 else ('↑' if _fdelta > 0.05 else '→')
                _ftrend = f"上月 {_fp:.2f}% ({_farrow}{abs(_fdelta):.2f})"
            st.markdown(unified_indicator_card(
                title='美國 Fed Funds Rate', nickname='美元資金成本錨',
                value_str=f'{_fc:.2f}%',
                band=resolve_band(_fc, FED_FUNDS_RATE_BANDS), bands=FED_FUNDS_RATE_BANDS,
                principle='聯邦資金有效利率月均(FRED FEDFUNDS),全球美元資金成本的定價錨',
                unit='%', date=_m8_fed.get('date', ''), extra=_ftrend,
            ), unsafe_allow_html=True)
            # v19.173 正名：原稱「MK 黃金拐點」易被誤讀為 Mann-Kendall 檢定，
            # 實際只是「CPI 與 Fed 同步月降」的兩點差分規則（見 macro_helpers
            # .detect_cpi_fed_double_top）。真 Mann-Kendall 在 shared/mk_test.py。
            st.caption('💡 與 CPI 配對：兩者同步月降 → ⭐ CPI×Fed 雙頂回落（多頭最佳買點）')
        else:
            st.markdown(unified_indicator_card_pending(
                title='美國 Fed Funds Rate', nickname='美元資金成本錨',
                principle='聯邦資金有效利率月均(FRED FEDFUNDS),全球美元資金成本的定價錨',
                source_note='聯邦資金月均利率（FRED FEDFUNDS）',
            ), unsafe_allow_html=True)
    
    with _s8c2[2]:
        # 批 V2(V1-n4):`_vcur8_v` 先判 → 非 dict 的 `_m8_vix` 短路走既有缺值卡,不再 `.get` 崩潰
        # 批 Z7(C7-n7):改判 `_vix_sane8` —— VIX 高於「數值異常」門檻時同樣走下方既有「待取得」卡
        if _vix_sane8 is not None and _m8_vix and _m8_vix.get('dates'):
            _vcur8 = _vix_sane8
            # M2N-f1：MA20 缺 → 標題拿掉「（MA20=…）」那段（只刪不加字），⛔ 不捏「MA20=0」。
            _vma8  = _finite_yoy(_m8_vix, 'ma20')
            _vma8_txt = f'（MA20={_vma8}）' if _vma8 is not None else ''
            # v18.284：VIX 燈號門檻統一至 SSOT（macro_buckets / MACRO_THRESHOLDS：22 黃 / 30 紅）
            # ⚠️ 2026-08-27：上面那句在本版之前是**假的** —— 它宣稱「統一至 SSOT」，
            #    下一行卻是 `_vcur8 >= 30` / `>= 22` 兩個字面值，全檔只 import 了
            #    MACRO_INFO_KEYS。數值碰巧一致，但改 SSOT 不會跟著動（§3.3 反捏造）。
            #    更難看的是**同一張圖內部就不一致**：下面 add_danger_hlines(_vfig8,'vix')
            #    畫的黃/紅線是真的讀 SSOT 的 —— SSOT 一改，線會動、文字和顏色不會動，
            #    圖上會出現「線在 25，字說 ≥22 才黃」這種自打嘴巴。
            #    本版改成真的讀同一份 spec，讓那句宣稱成真；**門檻值一個都沒動**
            #    （user 2026-06-26 已撤銷過「harmonize 統一值」，本輪只修文件說謊）。
            #    lazy import 沿用同檔 add_danger_hlines 的既有寫法（L5→L0，合法下行）。
            from shared.macro_buckets import SPECS_BY_KEY as _SPECS8
            _vspec8 = _SPECS8['vix']          # 與 add_danger_hlines 畫線用的是同一個 spec 物件
            _vc8   = TRAFFIC_RED if _vcur8 >= _vspec8.red else (
                TRAFFIC_YELLOW if _vcur8 >= _vspec8.yellow else TRAFFIC_GREEN)
            _vl8   = ('🚨 恐慌衝頂，強制空手' if _vcur8 >= _vspec8.red else
                      ('⚠️ 市場緊張，降低持倉' if _vcur8 >= _vspec8.yellow else '✅ 市場平靜'))
            import plotly.graph_objects as _go8
            _vfig8 = _go8.Figure()
            _vfig8.add_trace(_go8.Scatter(
                x=_m8_vix['dates'], y=_m8_vix['values'],
                mode='lines', line=dict(color='#58a6ff', width=1.5),
                fill='tozeroy', fillcolor='rgba(88,166,255,0.08)', name='VIX'))
            # v18.284：危險標準線改讀 SSOT（22 黃 / 30 紅），與頂部五桶 bar、SPEC §11 同源
            add_danger_hlines(_vfig8, 'vix')
            _vfig8.add_annotation(x=_m8_vix['dates'][-1], y=_vcur8,
                                  text=f'<b>{_vcur8}</b>', showarrow=True, arrowhead=2,
                                  font=dict(color=_vc8, size=12),
                                  bgcolor='#0d1117', bordercolor=_vc8)
            _vfig8.update_layout(
                height=170, margin=dict(l=35, r=60, t=30, b=20),
                paper_bgcolor='#0d1117', plot_bgcolor='#0d1117',
                font=dict(color='#8b949e', size=10), showlegend=False,
                xaxis=dict(showgrid=False, color='#484f58'),
                yaxis=dict(showgrid=True, gridcolor='#21262d', color='#484f58'),
                title=dict(text=f'VIX 恐慌指數 {_vcur8}{_vma8_txt}— {_vl8}',
                           font=dict(size=11, color=_vc8), x=0))
            st.plotly_chart(_vfig8, width='stretch')
        else:
            # 副標的 22 / 30 同樣改讀 spec：留字面值 = 留下一個會漂移的說謊點。
            from shared.macro_buckets import SPECS_BY_KEY as _SPECS8B
            _vspec8b = _SPECS8B['vix']
            st.markdown(kpi('VIX 恐慌指數', '待取得',
                            f'≥{_vspec8b.yellow:g}警戒 / ≥{_vspec8b.red:g}危機→強制空手',
                            '#484f58', '#0d1117'), unsafe_allow_html=True)
    
    # v18.194 fail trace：失敗 fetcher 錯誤碼浮上 UI（仿 Fund v19.43 RadarFailTrace）
    # 三狀態：① _macro_info 為空 → 未刷新或 outer 80s timeout 全失敗；② 有 _err_* → 局部失敗；③ 全綠 → 不顯示
    _err_label_map = {
        '_err_vix': 'VIX 恐慌指數',
        '_err_cpi': '美國核心 CPI',
        '_err_fed_funds': 'Fed Funds Rate',
        '_err_pmi': '🇹🇼 台灣 PMI',
        '_err_ndc': 'NDC 景氣燈號',
        '_err_export': '台灣出口 YoY',
    }
    _macro_errs = {k: v for k, v in _macro_info.items() if k.startswith('_err_')}
    # v18.349:6 個核心 macro_info key 走 SSOT,與「🔎 資料診斷」覆蓋率表
    #   (data_coverage._macro_keys)共用同一清單,杜絕 v18.282 類 key 漂移。
    from shared.macro_buckets import MACRO_INFO_KEYS
    _macro_has_data = any(k in _macro_info for k in MACRO_INFO_KEYS)
    if not _macro_has_data and _macro_info.get('_loaded_at'):
        with st.expander('🚨 總經拼圖全部失敗 — 點開看可能原因', expanded=True):
            st.markdown(f"- **載入時間**：`{_macro_info.get('_loaded_at', 'N/A')}`")
            st.markdown('- **全部 6 個 fetcher 都沒拿到資料**，可能原因（按機率）：')
            st.markdown('  1. **outer 80s timeout** — Streamlit Cloud → FRED/stat.gov.tw RTT 太慢')
            st.markdown('  2. **proxy_helper 失效** — NAS Squid proxy 連線異常')
            st.markdown('  3. **FRED API key 未設** — CPI/Fed Funds fallback 到公開 csv 較慢')
            if _macro_errs:
                st.markdown('- **各 fetcher 回報的錯誤碼**：')
                for _ek, _ev in _macro_errs.items():
                    st.markdown(f'  - **{_err_label_map.get(_ek, _ek)}**：`{scrub_secrets(_ev)}`')
    elif _macro_errs:
        with st.expander(f'🔍 部分指標載入失敗（{len(_macro_errs)} 項）— 點開看錯誤碼', expanded=False):
            for _ek, _ev in _macro_errs.items():
                st.markdown(f'- **{_err_label_map.get(_ek, _ek)}**：`{scrub_secrets(_ev)}`')
            st.caption('💡 截圖此面板回報 → 可定位是 API timeout / proxy / FRED key / data source down')
    
    # ── 總經基本面否決檢查（v19.176 P0-D 正名，原名「v4.0 總經否決權」）──
    #
    # 【為什麼改名】2026-08-05 實機同一次渲染，同一個名字在同一頁給出相反結論：
    #   本區 → 「✅ v4.0 總經否決權：無觸發」
    #   §三 籌碼 → 「🏛️ v4.0 總經否決權 🔴 紅燈 — 總經環境高風險」
    # 【根因】兩者**根本不是同一個判定**，只是撞名：
    #   - 本區是下面這組 inline 規則（VIX／台灣 PMI／美國核心 CPI／台灣出口／NDC），
    #     **完全不看外資期貨**，也從來沒有呼叫過 `V4StrategyEngine`。
    #   - §三 那張才是真的 `V4StrategyEngine.check_macro_veto()`（L2 Task 2），
    #     只看 VIX + 外資期貨口數。
    #   當日 VIX < 30（本區不觸發）但外資期貨空單過門檻（§三 紅燈）→ 各自都算對了，
    #   錯的是它們頂著同一個名字。
    # 【處置】不合併（輸入集與用途不同，合併＝行為變更；判定邏輯與門檻**零變更**），
    #   改為：① 正名（名稱走 L0 SSOT `config.VETO_*`）；② 標明判定範圍；
    #   ③ 與 §三 結論不一致時**主動揭露**（§1：不一致本身必須可見，
    #      不可隨便挑一個顯示、也不可假裝沒發生）。
    from src.config import (
        VETO_FUNDAMENTAL_INPUTS,
        VETO_FUNDAMENTAL_NAME,
        VETO_FUNDAMENTAL_SCOPE_NOTE,
        VETO_V4_ENGINE_NAME,
    )
    # M2N-f4（§1）：原以 `.get(k, default) < x` 比較 —— 值為 None／字串時 TypeError 炸掉 §八；
    # 改沿用上方 KPI 卡已算好的有限值（`_vcur8_v`／`_pv8_v`／`_cy8_v`／`_ey8_v`／`_sc8_v`，
    # 缺鍵／None／NaN／±inf／非數值一律為 None）。值非有限 → 該條件略過（同缺鍵時的既有行為）；
    # 分支、門檻、文案一字未動，訊息仍印原 dict 的值（有限時與比較用的是同一個物件）。
    # 批 Z7（C7-n7）：VIX 這一項（清單／可評估／缺項三處）改讀 `_vix_sane8`（與 KPI 卡同一個值）——
    #   高於「數值異常」門檻時當缺值 ⇒ 走既有「VIX待取得，未納入任何判斷」；門檻以下同一個物件。
    _veto8 = []
    if _vix_sane8 is not None and _vix_sane8 >= 30:
        _veto8.append(('🚨', f'VIX={_m8_vix["current"]} ≥ 30：全球流動性危機，無視所有技術面買訊，強制空手！', TRAFFIC_RED))
    if _pv8_v is not None and _pv8_v < 48:
        _veto8.append(('⚠️', f'🇹🇼 台灣 PMI={_m8_pmi["value"]} < 48：在地製造業需求急凍，若 SOX 仍漲為「無基之彈」，降低持股水位', TRAFFIC_YELLOW))
    if _cy8_v is not None and _cy8_v > 4.0:
        _veto8.append(('⚠️', f'核心CPI={_m8_cpi["yoy"]:.1f}% > 4%：通膨嚴峻，外資提款風險升高，注意匯率變動', TRAFFIC_YELLOW))
    if _ey8_v is not None and _ey8_v < -5:
        _veto8.append(('⚠️', f'台灣出口 YoY={_m8_exp["yoy"]:.1f}%：連續衰退，股價與基本面嚴重背離，謹慎追高', TRAFFIC_YELLOW))
    _crisis_buy = _sc8_v is not None and _sc8_v <= 16
    if _crisis_buy:
        _veto8.append(('💡', f'NDC燈號={_m8_ndc["score"]:.0f}分（藍燈）：實體景氣衰退但為左側交易黃金布局時機！低基期好股勇敢建倉', TRAFFIC_GREEN))
    
    # `💡` 是「危機入市」機會訊號，不算否決 → 只有非 💡 才算真的觸發。
    _has_veto = any(e[0] != '💡' for e in _veto8)
    # 四個來源任一有資料才算「本檢查可評估」；全空時不下任何結論（§1）。
    # M2N-f4：只算**有限值** —— 原判 dict 真值，dict 在、值為 None／NaN 時也算可評估，
    # 會印出假的「✅ 無觸發」。
    _fund_evaluable = any(_v is not None for _v in (_vix_sane8, _pv8_v, _cy8_v, _sc8_v))
    if _veto8:
        _exp_title = (f'🚨 {VETO_FUNDAMENTAL_NAME}已觸發（展開看詳情）' if _has_veto else
                      '💡 危機入市訊號（展開看詳情）')
        with st.expander(_exp_title, expanded=_has_veto):
            for _icon8, _msg8, _col8 in _veto8:
                st.markdown(
                    f'<div style="border-left:3px solid {_col8};padding:6px 12px;'
                    f'margin:4px 0;color:{_col8};font-size:13px;">{_icon8} {_msg8}</div>',
                    unsafe_allow_html=True)
    elif _fund_evaluable:
        # 批 D4 M2N-f6（客戶 2026-10-02 選 C2＝A）：五項有缺時把沒檢查到的項目講出來，
        #   ⛔ 不再一律宣稱「景氣／通膨／外需面無系統性風險訊號」。項目名取自
        #   `VETO_FUNDAMENTAL_INPUTS` 既有字樣；五項皆有值時原句一字不動。
        _fund_missing8 = [_nm for _vv, _nm in ((_vix_sane8, 'VIX'), (_pv8_v, '台灣 PMI'),
                                               (_cy8_v, '美國核心 CPI'), (_ey8_v, '台灣出口 YoY'),
                                               (_sc8_v, 'NDC 燈號')) if _vv is None]
        if _fund_missing8:
            st.success(f'✅ {VETO_FUNDAMENTAL_NAME}：無觸發'
                       f'（⚠️ {"／".join(_fund_missing8)}待取得，未納入任何判斷）')
        else:
            st.success(f'✅ {VETO_FUNDAMENTAL_NAME}：無觸發 — 景氣／通膨／外需面無系統性風險訊號')
    if _veto8 or _fund_evaluable:
        st.caption(f'📌 {VETO_FUNDAMENTAL_SCOPE_NOTE}')

    # ── 跨區一致性揭露（§1 Fail Loud：不一致本身必須看得見）──────────
    # 取數走 §三 的同一個入口 `read_v4_macro_veto()`，確保兩區吃**同一份輸入**
    # （同一個 VIX、同一份原始末筆的外資期貨口數；批 Z30（Z29-n2）起不再 ffill，末日缺值走 §三 既有「無法判定」）——
    # 否則「揭露分歧」自己就會變成新的分歧來源。
    # lazy import：與本檔其他 import 一致（避免 module load 時跑完整 dependency
    # chain），同層 L5 互相取用純函式，不涉跨層上行（§8.2）。
    try:
        from src.ui.tabs.macro.section_chips import read_v4_macro_veto
        _v4_light = read_v4_macro_veto()
    except Exception as _e_v4x:
        print(f'[section_mid/veto-cross] {type(_e_v4x).__name__}: {_e_v4x}')
        _v4_light = None
    # 批 Z3（總管改判，撤回 db7b2e2「驗收阻擋 2」的閘門 —— 有意識的更正，不是漏刪）：
    #   本框的職責是如實寫出 §三 那盞燈的實際狀態，而 `read_v4_macro_veto()` 就是 §三 自己的入口。
    #   §八 判 VIX 無效、但 §三 照樣判得出燈時（例 VIX=−5、0、−0.0、數字字串、bool），下方比對句
    #   「（§三 籌碼）：🔴 紅燈　看的是 VIX=-5.0、外資期貨=-40,000 口」是真話，且明確標示是 §三 看的值；
    #   閘門改走的「§三 …因 VIX 未取得而無法判定」在這些情況下反而是假話（§三 實際判出了燈）。
    #   真實優先於表面一致（§1）⇒ 不設閘門：§三 判得出就列它的實際輸入，`read_v4_macro_veto()`
    #   回 None 才走缺值句（與 fd989ae 相同）。根因「§三 收下無效 VIX」屬 section_chips、
    #   不在本批範圍，總管另登記為新項。

    if (_fund_evaluable and _v4_light is not None
            and str(_v4_light.get('status', '')).startswith('⬜') and not _has_veto):
        # 批 Z27（Z19-n6，客戶 2026-10-09 Q-z2＝A 核准字句）：§三 判「⬜ 無法判定」（VIX 有效、外資期貨未取得；
        #   VIX 無效時入口回 None，走下方既有缺值句）—— 那盞燈沒有結論，不得當成「有風險訊號」去比對而印
        #   「兩套判定結論不一致」框；改出與下方缺值句同款的 caption。🟢／🔴／🟡 等已判定狀態走原框，一字未動。
        #   總管裁定最小改動：只替換「原本會出框」的情境（`not _has_veto`）；本區已觸發時原本就不出框，維持不出。
        st.caption(
            f'（§三 籌碼的「{VETO_V4_ENGINE_NAME}」因外資期貨未取得而無法判定，'
            '本區與該燈暫時無法比對）')
    elif _fund_evaluable and _v4_light is not None:
        # 綠燈以外（🔴/🟡）都算「籌碼側有風險訊號」。
        _v4_risk = not str(_v4_light.get('status', '')).startswith('🟢')
        # 批 Z10（Y2-n10，§1）：§三 外資期貨缺值時 `_futures` 為 None（不再當 0）⇒ 走引擎既有缺值字「未取得」，
        #   不得 `None:,.0f` 拋 TypeError；有值時字串與修前逐字相同。
        _v4_fut_txt = ('未取得' if _v4_light['_futures'] is None
                       else f'{_v4_light["_futures"]:,.0f} 口')
        if _v4_risk != _has_veto:
            st.warning(
                f'⚖️ **同一頁的兩套判定結論不一致 —— 這不是系統算錯，'
                f'是它們看的資料本來就不同**\n\n'
                f'- **{VETO_FUNDAMENTAL_NAME}**（本區）：'
                f'{"🚨 已觸發" if _has_veto else "✅ 無觸發"}　'
                f'看的是 {VETO_FUNDAMENTAL_INPUTS}\n'
                f'- **{VETO_V4_ENGINE_NAME}**（§三 籌碼）：'
                f'{_v4_light.get("status", "?")}　'
                f'看的是 VIX={_v4_light["_vix"]:.1f}、'
                f'外資期貨={_v4_fut_txt}\n\n'
                f'👉 兩者不是同一個指標，不必也不該互相覆蓋；'
                f'實際持股水位一律以 🎚️ 建議持股油門 為準。'
            )
    elif _fund_evaluable and _v4_light is None:
        st.caption(
            f'（§三 籌碼的「{VETO_V4_ENGINE_NAME}」因 VIX 未取得而無法判定，'
            '本區與該燈暫時無法比對 —— 兩區都缺 VIX 時請先按'
            '「🚀 一鍵更新全部數據」）')


    # ── Section 八 v4.0 動態結論（VIX 否決權 × 估值/CLI 矩陣）────
    _bias_info8 = st.session_state.get('bias_info') or {}
    # 批 D4 M2N-f1 (a)：原 `.get('bias_240', 0)` 缺鍵捏成 0 → 矩陣印「年線乖離 0.0%」並落格給結論。
    #   改走同頁 `_finite_yoy`（缺鍵／None／NaN／±inf → None）；None 時改顯示載入提示（見下）。
    _b240_8_raw = _finite_yoy(_bias_info8, 'bias_240')
    _b240_8     = float(_b240_8_raw) if _b240_8_raw is not None else None
    # v19.170 一致性:缺值一律回 None,不得回 0.0。
    # 原式 `float(_m8_vix.get('current', 0)) if _m8_vix else None` 在
    # `macro_info['vix']` 存在但缺 'current' 時回 **0.0**,下游
    # `_cA = _vix_now8 is not None and _vix_now8 < 20` 會**偽造通過**三環第一環,
    # badge 印出假的「A VIX=0.0<20 ✅」。
    # 對齊 `src/services/allocation_service._read_vix()`(缺值/型別錯誤→None)。
    # 批 V1 D4-n1（§1）：原 `float(_vix_raw8)` 讓 NaN／±inf 過關 → 印出假綠燈
    #   「VIX nan 🟢 …未觸發 VIX 否決權」、badge「A VIX=nan」，且 apply_vix_veto(nan)。
    #   改沿用上方已算好的有限值 `_vcur8_v`（缺鍵／None／NaN／±inf／非數值一律 None）⇒
    #   走既有「VIX 數據載入中…」／「A VIX未知」路徑，且與上方缺項清單（M2N-f6）判定一致
    #   （數字字串原本這裡算有值、清單卻列「VIX 待取得」）。有限值時 float() 同一物件，輸出不變。
    #   批 Z3（V1-n2）起 `_vcur8_v` 另把 VIX ≤ 0 視同非有限（見上方取值處），同走這條缺值路徑；
    #   （V1-n5）其中「有值但無效」時那句改為子句界刪去「VIX 數據載入中，」的版本（見 `_vix_bad8`）。
    _vix_now8 = float(_vcur8_v) if _vcur8_v is not None else None
    # CLI：OECD CLI 榮枯線 = 100，取自 _m8_pmi（is_oecd_cli=True 時）
    _cli_8 = None
    if _m8_pmi and _m8_pmi.get('is_oecd_cli'):
        # 批 D4 M2N-f1 (b)：原 `.get('value', 100)` 缺鍵捏成 100 →「CLI=100.0（擴張）」。
        #   改有限值或 None ⇒ 走既有「CLI未知」。
        _cli_8 = float(_pv8_v) if _pv8_v is not None else None
    
    # VIX 防呆：若值 > 100 代表 API 錯置（批 Z7 C7-n7：門檻改讀本檔常數 `_VIX_ABNORMAL_ABOVE`，值未動、原句不動）
    if _vix_now8 is not None and _vix_now8 > _VIX_ABNORMAL_ABOVE:
        st.error(f'❌ VIX 數值異常（{_vix_now8:.0f}），疑似 API 變數映射錯誤，結論暫不顯示。請重新整理。')
    else:
        # ── 策略3：VIX 否決權（持股天花板）──────────────────────
        # v19.176 P0-D:本卡講的是 `allocation_service` 登記的那條天花板,
        # 名稱對齊該 cap 的正式 key **'VIX 否決權'**(shared/allocation_decision
        # `vix_veto_cap`)—— 與本區上方的「總經基本面否決檢查」、§三 籌碼的
        # 「v4 引擎風險燈」是**三件不同的事**,文案一律帶前綴避免又被讀成同一個。
        # v19.170 P0-1:三段燈號與敘述保留,但**持股百分比全部撤除** —— 本卡原本自己喊
        # 「建議持股 0~10%」/「持股上限壓縮在 30% 以下」,與 🎚️ 建議持股油門 打架。
        # 改為 apply_vix_veto() 把 VIX 登記成「天花板」,由建議持股 SSOT 統一仲裁,
        # 本卡只負責講「為什麼危險」。門檻沿用既有 20／30 不動。
        from src.services.allocation_service import apply_vix_veto
        apply_vix_veto(_vix_now8)
        if _vix_now8 is not None:
            if _vix_now8 >= 30:
                _hyc8 = TRAFFIC_RED
                _hyi8 = f'VIX {_vix_now8:.1f} ≥ 30'
                _hyc8t = ('🔴 系統性風險爆發，觸發 VIX 否決權！無視所有技術面多頭訊號，現金為王。'
                          '→ 已納入總持股上限（見上方 🎚️ 建議持股油門）')
            elif _vix_now8 >= 20:
                _hyc8 = TRAFFIC_YELLOW
                _hyi8 = f'VIX {_vix_now8:.1f}（20~30 警戒）'
                _hyc8t = ('🟡 波動率飆升，市場情緒轉恐慌。停止加槓桿，汰弱留強。'
                          '→ 已納入總持股上限（見上方 🎚️ 建議持股油門）')
            else:
                _hyc8 = TRAFFIC_GREEN
                _hyi8 = f'VIX {_vix_now8:.1f} < 20（平靜期）'
                _hyc8t = '🟢 全球風險情緒穩定，未觸發 VIX 否決權。回歸個股籌碼面與基本面操作。'
            st.markdown(strategy_conclusion(STRATEGY_TECHNICAL, _hyi8, _hyc8t, color=_hyc8), unsafe_allow_html=True)
        else:
            # 批 Z3（V1-n5）：有值但無效 → 子句界純刪後的句子；真的沒值 → 原句（判定見 `_vix_bad8`）。
            st.info('VIX 否決權暫無法判斷' if _vix_bad8
                    else 'VIX 數據載入中，VIX 否決權暫無法判斷')

        # ── 策略3：M1B-M2 資金動能（三段公式）────────────────────
        _m1b8_info = st.session_state.get('m1b_m2_info', {})
        # DL-f1-s16（§1）：原閘門只判 `is not None`，NaN／±inf 照樣算進下面三段分支
        #（nan ⇒ 落到「死亡交叉·資金退潮」、+inf ⇒「黃金交叉·熱錢狂潮」，數字印成 nan／inf）。
        # 閘門改用 `_finite_yoy`（None／NaN／±inf／非數值一律算缺，與 §七 同一個判定）⇒ 走既有
        #「載入後自動顯示」那一枝；下方三環 D 徽章共用同一組值 ⇒ 走既有「D M1B-M2未知」。
        # 分支、門檻、文案一位未動；兩個都有值時照舊（同一組物件）。
        # DL-f1-s17（客戶 2026-10-02 頁 1 ③「M1B 代理值：只顯示不計分」）：`^TWII` 動能代理 →
        # 當缺（＝空 dict）：策略3 走既有「載入後自動顯示」、下方三環 D 走既有「D M1B-M2未知」。
        # 非代理時不動（同一個物件）。
        if m1b_m2_for_scoring(_m1b8_info) is None:
            _m1b8_info = {}
        _m1b8_v = _finite_yoy(_m1b8_info, 'm1b_yoy')
        _m2b8_v = _finite_yoy(_m1b8_info, 'm2_yoy')
        if _m1b8_v is not None and _m2b8_v is not None:
            _m1b8 = float(_m1b8_v)
            _m2b8 = float(_m2b8_v)
            # M2N-f2：round 會產生 −0.0（例 3.001−3.004）→ `>= 0` 成立、印成「+-0.00%」。
            # `+ 0.0` 把 −0.0 正規化為 +0.0（IEEE 754：-0.0 + 0.0 == +0.0）；其餘值不變、分支不變。
            _gap8 = round(_m1b8 - _m2b8, 2) + 0.0
            # DL-f1-s5：Tier 3（^TWII 動能代理）時，gap 數字後綴 L0 既有註記（K1 不自擬），
            # 否則「積極作多強勢股」會被讀成央行真實資金行情的結論。
            # 只揭露：三段分支 / 顏色 / 結論文案一位未動；非代理時為空字串 → 逐字不變。
            _m1b8_badge = m1b_m2_proxy_badge(_m1b8_info)
            if _gap8 >= 1.0:
                _m1bc8 = TRAFFIC_GREEN
                _m1bi8 = f'M1B-M2 Gap = +{_gap8:.2f}%{_m1b8_badge}（黃金交叉·熱錢狂潮）'
                _m1bt8 = (f'🔥 資金動能強勁（M1B={_m1b8:.1f}% > M2={_m2b8:.1f}%），'
                          '熱錢湧入股市，積極作多強勢股。')
            elif _gap8 >= 0:
                _m1bc8 = TRAFFIC_GREEN
                _m1bi8 = f'M1B-M2 Gap = +{_gap8:.2f}%{_m1b8_badge}（資金溫和·中性擴張）'
                _m1bt8 = (f'💧 資金動能溫和（M1B={_m1b8:.1f}% ≥ M2={_m2b8:.1f}%），'
                          '無失血風險，回歸個股基本面與籌碼面操作。')
            else:
                _m1bc8 = TRAFFIC_YELLOW
                _m1bi8 = f'M1B-M2 Gap = {_gap8:.2f}%{_m1b8_badge}（死亡交叉·資金退潮）'
                _m1bt8 = (f'📉 資金動能趨緩（M1B={_m1b8:.1f}% < M2={_m2b8:.1f}%），'
                          '資金轉向定存或匯出，減碼等待訊號確認。')
            st.markdown(strategy_conclusion(STRATEGY_TECHNICAL, _m1bi8, _m1bt8, color=_m1bc8), unsafe_allow_html=True)
        else:
            st.info('M1B/M2 數據載入後自動顯示資金動能判斷')
    
        # ── 策略1：BIAS240 × 台灣出口 二維矩陣（v5.0）──────────────
        if _bias_info8 and _b240_8 is None:
            # 批 D4 M2N-f1 (a)：句型同上方 M1B/M2 的載入提示。
            st.info('年線乖離數據載入後自動顯示 BIAS240 × 台灣出口判斷')
        elif _bias_info8:
            _sql_b    = _b240_8
            # M2N-f8：原 `float(_m8_exp.get('yoy', 0)) if _m8_exp else None` —— 缺鍵捏成
            # 「台灣出口 YoY=+0.0%」進矩陣、None／'-' 崩潰、NaN／±inf 印 nan／inf 並落錯格。
            # 改沿用 KPI 卡同一組有限值 `_ey8_v` ⇒ 不可用時走下方既有「Export 無資料 → 降級用 CLI」
            # 分枝（文案一字未動）；有限值時 `float()` 作用在同一個物件 ⇒ 矩陣判定與文字逐字不變。
            _exp_yoy8 = float(_ey8_v) if _ey8_v is not None else None
            _exp_dt8  = _m8_exp.get('date', '') if _m8_exp else ''
            if _exp_yoy8 is not None:
                _exp_txt8 = f'台灣出口 YoY={_exp_yoy8:+.1f}%（{_exp_dt8}）'
                if _sql_b >= 15 and _exp_yoy8 >= 10:
                    _sqc8  = TRAFFIC_RED
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_exp_txt8} → 🚀 有基之彈'
                    _sqc8t = ('🚀 有基之彈（主升段狂熱）：高估值由強勁出口基本面支撐，'
                              '資金面與基本面完美共振。順勢作多，但需以月線作為嚴格停損，'
                              '跌破月線即走，切勿因多頭情緒追漲加碼。')
                elif _sql_b >= 15 and _exp_yoy8 < 0:
                    _sqc8  = TRAFFIC_RED
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_exp_txt8} → ⚠️ 無基之彈'
                    _sqc8t = ('⚠️ 無基之彈（史詩級泡沫）：股價嚴重高估且出口動能衰退，'
                              '純粹資金炒作泡沫，均值回歸壓力極大。'
                              '全面出清高本夢比個股，啟動長線倉位停利，切勿追高。')
                elif _sql_b >= 15:  # Export 0~10%
                    _sqc8  = TRAFFIC_YELLOW
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_exp_txt8} → ⚡ 高估技術整理'
                    _sqc8t = ('⚡ 技術嚴重過熱，出口尚可但未爆發：高位持多需謹慎，'
                              '嚴設 ATR 動態停損，逢高獲利了結部分倉位，'
                              '等待出口數據確認是否升為「有基之彈」格局。')
                elif _sql_b > 0 and _exp_yoy8 > 0:
                    _sqc8  = TRAFFIC_GREEN
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_exp_txt8} → 🟢 趨勢多頭'
                    _sqc8t = ('🟢 趨勢多頭（基本面支撐）：均線多頭發散且出口擴張，'
                              '可持股按原計畫操作，回歸個股財報與籌碼面選股，'
                              '等待更明確的突破訊號加碼。')
                elif _sql_b <= 0 and _exp_yoy8 > 0:
                    _sqc8  = '#58a6ff'
                    _sqi8  = f'年線乖離 {_sql_b:.1f}% × {_exp_txt8} → 💎 長線黃金坑'
                    _sqc8t = ('💎 長線黃金坑（超跌買點）：大盤超跌至年線之下，'
                              '但出口正在成長，實體基本面有撐。'
                              '大膽重壓具備 EPS 支撐的低基期錯殺股，左側分批建倉。')
                elif _sql_b <= 0 and _exp_yoy8 <= 0:
                    _sqc8  = '#8b949e'
                    _sqi8  = f'年線乖離 {_sql_b:.1f}% × {_exp_txt8} → 📉 景氣寒冬'
                    _sqc8t = ('📉 景氣寒冬（空頭格局）：技術面與基本面雙殺，'
                              '出口衰退且指數跌破年線，景氣收縮中。'
                              '多看少做，保留高比例現金，等待出口數據翻正再佈局。')
                else:
                    _sqc8  = '#8b949e'
                    _sqi8  = f'年線乖離 {_sql_b:.1f}% × {_exp_txt8} → 🟡 整理觀望'
                    _sqc8t = '🟡 指數在年線附近整理，等待方向確認後再布局，持股偏保守。'
            else:
                # Export 無資料 → 降級用 CLI
                _cli_txt8 = (f'CLI={_cli_8:.1f}（{"擴張" if _cli_8 >= 100 else "收縮"}）'
                             if _cli_8 is not None else 'CLI未知')
                if _sql_b >= 15 and _cli_8 is not None and _cli_8 >= 100:
                    _sqc8  = TRAFFIC_RED
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_cli_txt8}（CLI備援·有基之彈）'
                    _sqc8t = '🔥 技術嚴重過熱且 CLI 擴張，可順勢持多，嚴設月線停損。'
                elif _sql_b >= 15:
                    _sqc8  = TRAFFIC_RED
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}% × {_cli_txt8}（CLI備援·無基之彈）'
                    _sqc8t = '⚠️ 史詩級過熱，出口資料未取得，謹慎追高，嚴防崩盤。'
                elif _sql_b >= 0:
                    _sqc8  = TRAFFIC_GREEN
                    _sqi8  = f'年線乖離 +{_sql_b:.1f}%（趨勢多頭） {_cli_txt8}'
                    _sqc8t = '🟢 均線多頭，可持股操作，等待出口資料補充判斷。'
                elif _cli_8 is not None and _cli_8 > 100:
                    _sqc8  = '#58a6ff'
                    _sqi8  = f'年線乖離 {_sql_b:.1f}% × {_cli_txt8}（CLI備援·黃金坑）'
                    _sqc8t = '💎 CLI 擴張中大盤超跌，分批建倉低基期優質股。'
                else:
                    _sqc8  = '#8b949e'
                    _sqi8  = f'年線乖離 {_sql_b:.1f}%（整理·觀望） {_cli_txt8}'
                    _sqc8t = '🟡 台灣出口待取得，景氣尚未明確擴張，持股保守等待訊號。'
            st.markdown(strategy_conclusion(STRATEGY_VALUATION, _sqi8, _sqc8t, color=_sqc8), unsafe_allow_html=True)
            # I2(2026-08-10):上面 8 個分支全部以 `_sql_b`(= bias_240)當第一維,
            # 而 TWII 歷史不足 240 天時它其實是「距 MA<N> 的乖離」
            # (見 macro_snapshot.compute_twii_bias)。矩陣的判定式(>=15 / >0 / <=0)
            # 本批一行未動,只在卡片下方把「這一維是估算」講出來 —— 徽章塞進 8 個
            # f-string 會讓「（估算）」黏在「→ 🚀 有基之彈」後面被讀成結論是估算的,
            # 反而更容易誤解,故採整段獨立揭露。
            _mid_bias_note = _bias_est_note(_bias_info8)
            if _mid_bias_note:
                st.caption(_mid_bias_note)

        # ── ⚔️ 攻擊火力分級（三環公式 SSS/A/B）────────────────────
        with st.expander('⚔️ 攻擊發動判定 — 三環公式 + 火力分級', expanded=True):
            # 取得需要的變數
            _li8      = st.session_state.get('li_latest')
            _fut8     = None
            if _li8 is not None and hasattr(_li8, 'empty') and not _li8.empty and '外資大小' in _li8.columns:
                try:
                    # 批 D4 M2N-f1 (c)：NaN／±inf → None ⇒ 走既有「B 期貨未知」（原印「B 期貨=nan口」）。
                    _fut8_raw = _finite_yoy({'v': _li8.iloc[-1].get('外資大小', 0)}, 'v')
                    _fut8 = float(_fut8_raw) if _fut8_raw is not None else None
                except Exception:
                    pass
            _cl8d     = st.session_state.get('cl_data', {})
            # v19.175 P0:`.get('inst', {})` 的預設值只在 key 不存在時生效;
            # key 在、值為 None(上游三大法人全敗)時會讓下一行 genexpr 拋
            # `TypeError: 'NoneType' object is not iterable` 炸掉總經分頁。
            # 收斂 + log 走 L2 SSOT(§1:缺失照樣顯示成「E 外資未知」)。
            _inst8    = coerce_inst_dict(_cl8d, where='section_mid')
            _fk8      = next((k for k in _inst8 if '外資' in str(k)), None)
            # 批 Z33（第 2／3 項，修正錯誤）：外資淨額未觀測（L1 缺列預填 0／L3 補零推出的假淨額）⇒ 走既有「E 外資未知」。
            _fnet8    = (_inst8.get(_fk8, {}).get('net', None)
                         if _fk8 and is_net_observed(_inst8, _fk8) else None)
            _twii8    = tw_s.get('台股加權指數', {})
            _twd8     = tw_s.get('新台幣匯率', {})
            _sox8     = intl_s.get('費城半導體 SOX', {})
            _nvda8    = tech_s.get('輝達 NVDA', {})
            # M2N-f7：原 `float(_m8_exp.get('yoy', 0)) if _m8_exp else None` —— 缺鍵捏成
            # 「C 出口=+0.0%」、None → TypeError、'-' → ValueError（炸出 render_section_mid）、
            # NaN →「+nan%」。改沿用 KPI 卡同一組有限值 `_ey8_v` ⇒ 一律走既有「C 出口未知」。
            # 有限值時 `float()` 作用在同一個物件 ⇒ `_cC` 判定與徽章文字逐字不變。
            # 產線來源（macro_snapshot 六條出口路徑）一律給 Python float，無數字字串。
            _exp_c    = float(_ey8_v) if _ey8_v is not None else None
            _gap8c    = None
            # DL-f1-s16：與上方策略3 同一組有限值（`_m1b8_v`／`_m2b8_v` 與 `_m1b8_info` 同層
            # 定義，不是策略3 分支內的變數）。
            if _m1b8_v is not None and _m2b8_v is not None:
                try:
                    # M2N-f5：同策略3 M2N-f2 —— round 可產生 −0.0，`{:+.2f}` 會印成「-0.00%」。
                    # `+ 0.0` 把 −0.0 正規化為 +0.0；其餘值不變、`_cD` 判定不變。
                    _gap8c = round(float(_m1b8_v) - float(_m2b8_v), 2) + 0.0
                except Exception:
                    pass
            # DL-f1-s5：第二環 D 徽章印的是同一個 M1B-M2 數字 → 代理時同樣後綴 L0 既有註記
            # （K1 不自擬）。刻意在此處自取、不沿用上面策略3 的 `_m1b8_badge`
            # （那個變數只在策略3 分支內才有定義，跨區塊借用 = 日後條件一改就 NameError）。
            # 只揭露：`_cD` 判定、徽章顏色、第二環計數與火力分級一位未動；非代理時為空字串。
            _gap8c_badge = m1b_m2_proxy_badge(_m1b8_info)
    
            # 三環條件評估
            _cA = _vix_now8 is not None and _vix_now8 < 20
            _cB = _fut8 is not None and _fut8 > -15000
            _cC = _exp_c is not None and _exp_c >= 10
            _cD = _gap8c is not None and _gap8c >= 1.0
            _cE = _fnet8 is not None and _fnet8 >= 100
            # ── v19.183 D2:把「未取得」與「未達標」分開(§1 降級須可見)──────────
            # 舊寫法 `float(x.get('pct') or 0)` 把三種狀態壓成同一個 0.0:
            #   ① 真的平盤 0.00%  ② dict 存在但沒有 'pct'  ③ 整個 dict 沒抓到。
            # 判定結果都是「條件不成立」(這點沒錯,也刻意不改),但**徽章文字**會
            # 一律寫成「未雙漲 / 點火」,等於對使用者宣稱「我查過了,沒發生」——
            # 實際上可能是根本沒查到。三個布林值 `_cF` / `_cG` 的真值 100% 不變,
            # 只多出「資料未取得」這第三種顯示態。
            def _pct_or_none(_stats):
                if not isinstance(_stats, dict):
                    return None
                _v = _stats.get('pct')
                if _v is None:
                    return None
                try:
                    _f = float(_v)
                except (TypeError, ValueError):
                    return None
                return None if _f != _f else _f
            _twii_pct8 = _pct_or_none(_twii8)
            _twd_pct8  = _pct_or_none(_twd8)
            _sox_pct8  = _pct_or_none(_sox8)
            _nvda_pct8 = _pct_or_none(_nvda8)
            _cF_known = _twii_pct8 is not None and _twd_pct8 is not None
            _cG_known = _sox_pct8 is not None or _nvda_pct8 is not None
            _cF = _cF_known and _twii_pct8 > 0 and _twd_pct8 < 0
            _cG = ((_sox_pct8 is not None and _sox_pct8 >= 1.5) or
                   (_nvda_pct8 is not None and _nvda_pct8 >= 2.0))
    
            _ring1_pass = _cA and _cB
            _ring2_cnt  = int(_cC) + int(_cD)
            _ring3_cnt  = int(_cE) + int(_cF) + int(_cG)
    
            # v19.170:真值判斷改 `is not None` —— VIX 若真為 0 會被 `if _vix_now8`
            # 當成「未知」而印錯 badge(其餘 _vix_now8 用法本來就已是 is not None)。
            _r1_html = (cond_badge(_cA, f'A VIX={_vix_now8:.1f}<20' if _vix_now8 is not None else 'A VIX未知') + ' ' +
                        cond_badge(_cB, f'B 期貨={_fut8:,.0f}口' if _fut8 is not None else 'B 期貨未知'))
            _r2_html = (cond_badge(_cC, f'C 出口={_exp_c:+.1f}%' if _exp_c is not None else 'C 出口未知') + ' ' +
                        cond_badge(_cD, f'D M1B-M2={_gap8c:+.2f}%{_gap8c_badge}' if _gap8c is not None else 'D M1B-M2未知'))
            # v19.170 P0-1 順手修 bug:原三元運算兩邊字串相同(True/False 都印「F 股匯雙漲」),
            # 條件未成立時等於謊報。改成未成立顯示「F 股匯未雙漲」。
            # v19.183 D2 補完 —— 上一版只修了 F 的兩態,漏了兩件事:
            #   ① G 的徽章**至今仍兩態同字**(灰色也寫「G SOX/NVDA點火」)= 同一個謊報;
            #   ② F/G 都沒有第三態 —— 資料沒抓到時寫「未雙漲 / 未點火」,是把
            #      「不知道」講成「查證過沒發生」(§1)。
            _r3_html = (cond_badge(_cE, f'E 外資={_fnet8:+.0f}億' if _fnet8 is not None else 'E 外資未知') + ' ' +
                        cond_badge(_cF, ('F 股匯雙漲' if _cF else 'F 股匯未雙漲')
                                        if _cF_known else 'F 股匯資料未取得') + ' ' +
                        cond_badge(_cG, ('G SOX/NVDA點火' if _cG else 'G SOX/NVDA未點火')
                                        if _cG_known else 'G SOX/NVDA資料未取得'))

            # v19.170 P0-1:第一環(解除保險)未過 → 登記成「天花板」交給建議持股 SSOT 仲裁,
            # 本卡不再自行輸出 `_atk_pct`(原「持股 0~20%」…),只保留火力分級文字,
            # 根治「同畫面三環說 0~20%、油門說 30~50%」的矛盾。
            from src.services.allocation_service import (
                apply_ring_gate, get_allocation, register_conflict,
                ring1_data_incomplete_note,
            )
            _ring_detail = (
                (f'A VIX={_vix_now8:.1f}' if _vix_now8 is not None else 'A VIX 未知')
                + '／'
                + (f'B 外資期貨={_fut8:,.0f}口' if _fut8 is not None else 'B 外資期貨未知')
                + ' — 大環境有鬼，技術面突破視為誘多'
            )
            apply_ring_gate(_ring1_pass, detail=_ring_detail)

            # 批 Z34（Z3-n8＋C8-n8，客戶 2026-10-10 Q-z13＝A）：第一環沒過、但沒有任何「已知且不利」的條件
            #   （只因 VIX／外資期貨未取得）⇒ L3 `_derive_intrinsic_caps` 同一規則下**未套用**第一環天花板，
            #   修前卻畫「🚫 禁止攻擊」＋操作指示＋腳註「已納入本環天花板」。改走同 tab 既有「⬜ 無法判定」＋同檔灰，
            #   說明句沿用 L3 既有句（`ring1_data_incomplete_note`，逐字），不給操作指示；腳註刪「（已納入本環天花板）」。
            #   判定只用上方既有 `_cA`／`_cB`（門檻一位未動）；有已知不利條件時（L3 有套天花板）走原分支、逐字不變。
            _ring1_known_fail = ((_vix_now8 is not None and not _cA)
                                 or (_fut8 is not None and not _cB))
            _ring1_undecided = not _ring1_pass and not _ring1_known_fail
            if _ring1_undecided:
                _atk_color = '#8b949e'
                _atk_grade = '⬜ 無法判定'
                _atk_txt = ring1_data_incomplete_note(
                    vix_known=_vix_now8 is not None, fut_known=_fut8 is not None)
            elif not _ring1_pass:
                _atk_color = TRAFFIC_RED
                _atk_grade = '🚫 禁止攻擊'
                _atk_txt = ('第一環未通過（VIX過高 或 外資重兵空單）：'
                            '大環境有鬼，任何技術面突破均為誘多，嚴格停損保留現金。')
            elif _ring2_cnt >= 2 and _ring3_cnt >= 2:
                _atk_color = '#f0e040'
                _atk_grade = '🚀 SSS 級全面總攻'
                _atk_txt = ('三環齊備、資金面與基本面完美共振：天時地利人和。'
                            '勇敢追擊強勢突破股，重壓半導體主流。')
            elif _ring2_cnt >= 1 and _ring3_cnt >= 1:
                _atk_color = TRAFFIC_RED
                _atk_grade = '🔥 A 級強勢進攻'
                _atk_txt = ('標準順風局：第二環（燃料）、第三環（點火）各至少一條通過。'
                            '順勢佈局，汰弱留強，跌破 10MA 停損。')
            elif _ring3_cnt >= 1:
                _atk_color = TRAFFIC_YELLOW
                _atk_grade = '🛡️ B 級試探性建倉'
                _atk_txt = ('大環境無足夠燃料，但短線有點火訊號。'
                            '屬於「跌深反彈」或「區間震盪」，打帶跑策略，見好就收。')
            else:
                _atk_color = '#8b949e'
                _atk_grade = '⏸️ 暫不進攻'
                _atk_txt = '三環條件均不足，等待更明確訊號，保守觀望。'

            # 火力分級偏多、但實際持股已被總經／VIX 硬否決壓到防禦帶 → 誠實登記為
            # 「被壓制的反向訊號」,顯示在 🎚️ 建議持股油門 的「為何是這個持股數字」。
            if _ring2_cnt >= 1 and _ring3_cnt >= 1:
                _atk_alloc = get_allocation()
                if _atk_alloc.final_hi is not None and _atk_alloc.final_hi <= 20:
                    register_conflict('三環火力分級偏多，但已被總經／VIX 硬否決壓制')

            st.markdown(
                f'<div style="background:#0d1117;border:2px solid {_atk_color};border-radius:12px;padding:16px;margin:8px 0;">'
                f'<div style="font-size:18px;font-weight:900;color:{_atk_color};">{_atk_grade}</div>'
                f'<div style="font-size:14px;color:#c9d1d9;margin:4px 0;">{_atk_txt}</div>'
                f'<div style="margin-top:10px;font-size:12px;color:#8b949e;">第一環（解除保險）：{_r1_html}<br>'
                f'第二環（確認燃料）：{_r2_html}<br>'
                f'第三環（點火訊號）：{_r3_html}</div>'
                f'<div style="margin-top:10px;font-size:11px;color:#d29922;">'
                f'📌 本判定僅提供「火力分級」；實際持股請看 🎚️ 建議持股油門'
                f'{"" if _ring1_undecided else "（已納入本環天花板）"}</div>'
                f'</div>', unsafe_allow_html=True)
    
