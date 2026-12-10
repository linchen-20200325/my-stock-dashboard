"""src/services/market_assessment_apply.py — 市場評估 apply + mkt_info write(P3-D13 v18.392)。

從 tab_macro inline 抽出(原 line 368-420,~53 LOC)。

職責(L3 service):
- 從已載入的 inst / tw_raw / m1b_m2_info 算出 market_regime
- get_market_assessment 主路徑;失敗時備援 df_index=None 重抓
- 融資 signals append(SSOT thresholds:MARGIN_BALANCE_OVERHEAT/WARN)
- 寫 st.session_state['mkt_info']

§8.2 L3:純 compute(call L2 get_market_assessment)+ session write。
"""
from __future__ import annotations

import sys as _sys_a6
import traceback

import streamlit as st

from shared.macro_provenance import is_m1b_m2_proxy  # DL-f1-s17／s23：代理值不計分（L0 SSOT）
from shared.macro_provenance import adl_df_is_proxy  # DEC-074 B：代理廣度不計分（L0 SSOT，fail-safe）
from shared.inst_net import is_net_observed  # 批 Z35（Q-z16）：外資淨額未觀測（L1 預填／L3 補零推出）不當真值
from shared.signal_thresholds import (
    MARGIN_BALANCE_OVERHEAT_THRESHOLD_YI,
    MARGIN_BALANCE_WARN_THRESHOLD_YI,
)
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)


def compute_and_apply_market_assessment(
    *,
    inst: dict,
    tw_raw: dict,
    margin,
    df_adl=None,
) -> None:
    """計算市場狀態 + 寫 st.session_state['mkt_info']。

    參數:
        inst: 三大法人 dict({外資/陸資, 投信, 自營商: {'net': ...}})
        tw_raw: 台股 raw OHLCV dict(由 fetch_macro_bundle 取)
        margin: 融資餘額(億)或 None
        df_adl: ADL DataFrame(由 fetch_adl 取得,含 `ad_ratio` 欄位)或 None。
                v18.449 新增:市場廣度真值來源;None = 不納入評分(§1 寧缺勿假,
                不塞假中性值)。

    內部處理:
        - 從 inst 取「外資」淨買賣 net(億)→ 乘 1e8 還原元
        - tw_raw.get('台股加權指數')→ 大盤 DF
        - session_state.m1b_m2_info → M1B-M2 gap
        - df_adl 最後一列的 ad_ratio → 市場廣度(選填)
        - get_market_assessment(...)主路徑,空時 df_index=None 備援
        - 融資 signals append 三段燈
        - 寫 mkt_info session_state

    §1 Fail Loud:全敗時 print exception + 不寫(不蓋既有 stale)。
    """
    from src.services import get_market_assessment

    try:
        # ── P1 v19.470:預設值自 `0` 改 `None` ────────────────────────────
        # 舊註解自陳「0 = 尚無資料」—— 這正是問題:0 在 `market_regime` 裡是一個
        # **合法的市場觀測值**(買賣相抵),不是缺值標記。兩者共用同一個編碼,
        # 等於把「不知道」寫成一個看起來正常的數字(§1)。三態化後由 None 表示
        # 「沒拿到」,0.0 保留給「真的持平」。
        _foreign_net_loaded = None
        # 批 Z35（Q-z16，客戶 2026-10-10 核准 A'）：外資淨額未觀測 ⇒ 當缺值（分數 0 不變），
        #   不得再顯示「外資買賣相抵（持平）」；文案改由 L2 依本旗標走同頁既有不帶原因的缺值字。
        _foreign_unobserved = False
        for _k, _v in inst.items():
            if '外資' in _k:
                _net_v = _v.get('net')
                if not is_net_observed(inst, _k):
                    _foreign_unobserved = True
                elif _net_v is not None:
                    _foreign_net_loaded = float(_net_v) * 1e8
                break
        _twii_df_loaded = tw_raw.get('台股加權指數')
        print(f'[市場評估] 大盤DF shape={getattr(_twii_df_loaded,"shape",None)}, '
              f'columns={list(getattr(_twii_df_loaded,"columns",[]))}, '
              f'外資淨={"未取得" if _foreign_net_loaded is None else f"{_foreign_net_loaded/1e8:.1f}億"}')
        # 取得 M1B-M2 資金活水資料(資金面評分維度)
        _m1b2 = st.session_state.get('m1b_m2_info') or {}
        _m1b2_gap = (round(float(_m1b2['m1b_yoy']) - float(_m1b2['m2_yoy']), 2)
                     if _m1b2.get('m1b_yoy') is not None and _m1b2.get('m2_yoy') is not None
                     else None)
        # ⚠️ 2026-08-19 實測:`m1b_m2_gap_prev` 全 repo **只有這一個讀取點,
        #    零個寫入點** —— 線上恆為 None,`market_regime` ⑤ 的「+1 分(活水正向
        #    且上升)」分支**在線上從未觸發過**,最多只能拿 +0.5。而校準腳本用
        #    `iloc[-22]` 有真的 prev ⇒ 兩邊連可達分數空間都不同。
        #    本次不補寫入端:整條腿已停用(`M1B_M2_LEG_ENABLED = False`),
        #    補了也沒人用。**列為復活前置條件之一** —— 若日後把腿打開卻沒補
        #    寫入端,線上就會靜默地少一分,又是一次「兩套系統」。
        _m1b2_prev = _m1b2.get('m1b_m2_gap_prev')  # 上月 gap(現況恆 None,見上)
        # DL-f1-s17／s23（客戶 2026-10-02 頁 1 ③「只顯示不計分」）：代理旗標交給 L3 —— 不計分，
        # 腿停用時 chip 標既有代理註記。
        _m1b2_is_proxy = is_m1b_m2_proxy(_m1b2)
        # 市場廣度真值(v18.449):df_adl 最後一列的 ad_ratio(0-100% 上漲家數佔比)。
        # 無資料/空值 → None(不納入評分,§1 寧缺勿假,不塞假中性值)。
        _ad_ratio_loaded = None
        # DEC-074 B（客戶 2026-10-23）：末列為代理（估算）家數、或缺 `is_proxy` 欄（fail-safe）
        # ⇒ 值交給 L3 只顯示（`ad_ratio_display`）、**不計分**（`ad_ratio=None`、不進分母、不列缺失）。
        _ad_ratio_is_proxy = False
        _ad_ratio_display = None
        try:
            if df_adl is not None and not df_adl.empty and 'ad_ratio' in df_adl.columns:
                _v_adr = df_adl['ad_ratio'].iloc[-1]
                if _v_adr == _v_adr:  # NaN 自身不等於自身
                    if adl_df_is_proxy(df_adl):
                        _ad_ratio_is_proxy = True
                        _ad_ratio_display = float(_v_adr)
                    else:
                        _ad_ratio_loaded = float(_v_adr)
        except Exception as _e_adr:
            print(f'[市場評估] ad_ratio 解析失敗(不納入評分):{type(_e_adr).__name__}: {scrub_secrets(str(_e_adr))}')
        # 只在代理時才多帶兩個 kwarg（非代理時呼叫形狀逐字同修前；同 M1B 側車「只在代理時才加」的慣例）。
        _adr_proxy_kw = ({'ad_ratio_is_proxy': True, 'ad_ratio_display': _ad_ratio_display}
                         if _ad_ratio_is_proxy else {})
        _mkt_loaded = get_market_assessment(
            df_index=_twii_df_loaded,
            foreign_net=_foreign_net_loaded,
            m1b_m2_gap=_m1b2_gap,
            m1b_m2_prev=_m1b2_prev,
            ad_ratio=_ad_ratio_loaded,
            m1b_m2_is_proxy=_m1b2_is_proxy,
            foreign_net_unobserved=_foreign_unobserved,
            **_adr_proxy_kw,
        )
        if _mkt_loaded:
            _append_margin_signals(_mkt_loaded, margin)
            st.session_state['mkt_info'] = _mkt_loaded
            print(f'[市場評估] 成功:{_mkt_loaded.get("label")} 評分{_mkt_loaded.get("score")}')
        else:
            # 備援:直接用 yfinance 重抓
            # ── 2026-08-19:備援分支補傳 m1b_m2_gap / m1b_m2_prev ────────────────
            # 原本主分支(上方)有傳、備援分支沒傳,於是**同一天走哪條路徑會算出不同分數**:
            # `market_regime` 的 `_max` 是 `4.0 + (ad_ratio 有值) + (m1b_m2_gap 有值)`,
            # 少傳一條腿 ⇒ 分母 6→5 ⇒ 同一組原始 score 的百分比**上升**。
            # 實測(2007-2026 n=4,789 重建):max_score 5 vs 6 讓 12.4% 的交易日換 tier,
            # 而換燈方向偏綠(轉守→中性偏多 366 天)。也就是「資料缺失」被編碼成「利多」,
            # 與 P1(commit 5ab04cf)修的 6 處是同一類病、方向相反。
            print('[市場評估] df_index 失敗,用 yfinance 備援')
            _mkt_fb = get_market_assessment(df_index=None, foreign_net=_foreign_net_loaded,
                                            m1b_m2_gap=_m1b2_gap, m1b_m2_prev=_m1b2_prev,
                                            ad_ratio=_ad_ratio_loaded,
                                            m1b_m2_is_proxy=_m1b2_is_proxy,
                                            foreign_net_unobserved=_foreign_unobserved,
                                            **_adr_proxy_kw)
            if _mkt_fb:
                _append_margin_signals(_mkt_fb, margin)
                st.session_state['mkt_info'] = _mkt_fb
                print(f'[市場評估] 備援成功:{_mkt_fb.get("label")}')
    except Exception as _me:
        print(f'[市場評估 ERROR] {scrub_secrets(str(_me))}')
        print(scrub_secrets(traceback.format_exc()), file=_sys_a6.stderr)


def _append_margin_signals(mkt_dict: dict, margin) -> None:
    """融資餘額三段燈號 append 到 mkt_dict['signals']。"""
    if not margin:
        return
    if margin > MARGIN_BALANCE_OVERHEAT_THRESHOLD_YI:
        mkt_dict['signals'].append('🔴 融資極度危險（>3400億）')
    elif margin > MARGIN_BALANCE_WARN_THRESHOLD_YI:
        mkt_dict['signals'].append('⚠️ 融資警戒（>2500億）')
    else:
        mkt_dict['signals'].append(f'✅ 融資安全（{margin:.0f}億）')
