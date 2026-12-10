"""src/services/macro_fetch_orchestrator.py — 7-job 並行 fetch orchestrator(P3-D4 v18.389 抽出)。

從 tab_macro.render_tab_macro 內 spinner-internal 區塊抽出(原 line 607-840)。

職責(L3 service):
- 並行 fetch 7 個資料源:intl/tw/tech/inst/margin/adl/li
- ThreadPoolExecutor with per-job timeout + global as_completed timeout
- shutdown(wait=False) + cancel_futures(避免 stuck thread 拖外層)
- FinMind inst rescue(API quota 用罄 / TWSE BFI82U 全敗時 fallback)
- importlib.reload(leading_indicators)(主執行緒一次性,worker thread 只 call build_leading_fast)

不負責(留 caller / tab_macro):
- st.spinner / st.empty UI 呈現
- st.session_state 寫入(cl_data / cl_ts / _last_inst / _last_margin / li_latest)
- ADL debug message UI 顯示(透過 bundle 回傳,caller 自行 set/pop)

§8.2 分層:L5 UI Tab → L3 Service(本檔)→ L1 Data(fetch_*)。
§1 Fail Loud:任何 fetcher 失敗收 None,FinMind rescue 失敗 print + 維持 None,不靜默吞。
"""
from __future__ import annotations

from src.config import FINMIND_API_URL  # Batch 10b v18.412 SSOT
from shared.margin_schema import TWD_PER_YI  # 元 → 億 換算 SSOT(L0,§4.1)
from shared.inst_net import InstNetDict  # 2026-09-27 外資「未觀測」旗標(加性,L0)
from shared.inst_labels import (  # 批 Z40 法人身分別判定 SSOT(L0)
    is_finmind_dealer, is_finmind_foreign_investor, is_foreign_dealer_label)

import datetime as _dt
import time as _time
from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import TimeoutError as _FutTimeoutError
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

# v19.170:Python < 3.11 的 concurrent.futures.TimeoutError 並非 builtins.TimeoutError
# 的別名(3.11 起才合併)。原本只 `except TimeoutError` 在舊版會漏接 → as_completed
# 超時直接炸穿 fetch_macro_bundle,整包資料全失。用 tuple 同時涵蓋兩者。
_TIMEOUT_EXC = (_FutTimeoutError, TimeoutError)


def fetch_macro_bundle(
    *,
    load_heavy: bool,
    prev_cl_data: dict,
    fm_token: str,
    li_token: str,
    bps_session=None,
    intl_map: dict,
    tw_map: dict,
    tech_map: dict,
    fetch_single,
    fetch_institutional,
    fetch_margin_balance,
    fetch_adl,
    on_job_done=None,
) -> dict:
    """並行 fetch 7 個資料源 + FinMind inst rescue,回傳 unified bundle(無 session_state 副作用)。

    參數:
        load_heavy: bool       是否抓重資料(inst/margin/adl/li);冷啟動 False → 沿用 prev_cl_data
        prev_cl_data: dict     上一輪 cl_data(冷啟動用)
        fm_token: str          FinMind token(inst rescue 用)
        li_token: str          先行指標用 token
        bps_session: Session | None
                               FinMind inst rescue 用的 requests session。
                               F2(2026-08):預設 None → 由本層向 L1 取
                               (`proxy_helper.build_unverified_proxy_session`)。
                               原本由 L5 `tab_macro` 呼叫 `app._bps()` 後注入 ——
                               那條路同時是 L5→L6 上行 import(V-UP-APP-1)與
                               「L6 造 requests.Session」(V-APP-1)。現在 L5 不再
                               碰 session,取數細節收在 L3/L1。
                               ⚠️ 建立時機刻意維持「進 fetch_macro_bundle 就建」
                               (與舊版 caller 端 `bps_session=_bps()` 同一時點),
                               不改為延後到 rescue 分支才建 —— 避免順手引入
                               本批未驗證的時序差異。
        intl_map/tw_map/tech_map: dict  各市場 ticker 對照(name → symbol)
        fetch_single/...:      L1 fetcher callables(由 caller 注入,避 L3→L1 import 循環)
        on_job_done:           callable | None(T3-1 2026-09-09 新增,**keyword-only、預設 None**)
                               每個 job 有結論時被呼叫一次:
                               `on_job_done(name: str, ok: bool, detail: str)`。
                               `ok` 只代表「這個 job 沒有以例外 / 逾時收場」,
                               **不代表資料非空**(inst 全敗會回 `{}`,那是 ok=True
                               + 下游自行判空;判空是 caller 的事,不是本層的)。
                               ⚠️ 用途是**進度回報**(頁1 的 `st.status` 逐來源顯示),
                               不是控制流:回呼自己拋例外時本層 print 後繼續,
                               **不影響任何 job 的結果**(取數不該被 UI 拖累)。
                               ⚠️ 呼叫執行緒:一律在**呼叫 `fetch_macro_bundle` 的
                               那條執行緒**(as_completed 迴圈裡),不是 worker ——
                               所以直接呼叫 streamlit widget 是安全的。
                               不傳 = 一行行為都不變(既有兩個 caller 皆不傳)。

    回傳:
        {
            'intl_raw': dict, 'tw_raw': dict, 'tech_raw': dict,
            'inst': dict, 'inst_date': str | None, 'margin': float | None,
            'df_adl_raw': DataFrame | None, 'df_li_a': DataFrame | None,
            'adl_debug_msg': str | None,  # 失敗時 caller setdefault 到 session_state
            'elapsed_s': float,
        }
    """
    _t_start = _time.time()

    def _notify(_name: str, _ok: bool, _detail: str = '') -> None:
        """回報單一 job 的結論給 caller(進度用)。**回呼壞掉不得影響取數。**"""
        if on_job_done is None:
            return
        try:
            on_job_done(_name, bool(_ok), scrub_secrets(str(_detail)))   # A-6：單一出口洗金鑰
        except Exception as _e_cb:   # noqa: BLE001 — §1:出聲但不擋取數
            print(f'[並發] ⚠️ on_job_done({_name!r}) 回呼失敗,已略過:'
                  f'{type(_e_cb).__name__}: {scrub_secrets(str(_e_cb))}')

    # F2:caller 未注入 session 時,本層(L3)向 L1 取 SSOT。
    # 時點對齊舊版(caller 端 `bps_session=_bps()`),不延後到 rescue 分支。
    if bps_session is None:
        from src.data.proxy.proxy_helper import build_unverified_proxy_session
        bps_session = build_unverified_proxy_session()

    # ── 並發任務定義 ────────────────────────────────────
    # v18.193 perf:3 個 job 內部從 ticker 序列改為內層 ThreadPoolExecutor 並行
    # (原 N×fetch_single 序列 → max(t);fetch_single /tmp pickle 30 分鐘 cache 不變、
    # DX-Y.NYB→DX=F→UUP 備援邏輯不變)
    # v19.170(P0-2 穩定性):原內層為 `{_f_in[_ft]: _ft.result() for _ft in _f_in}`
    # — 完全沒帶 timeout 也不是 as_completed。任一 ticker 卡死(yfinance socket
    # hang / proxy 無回應)就會一路阻塞到外層 30s job timeout,外層再把「整個 job」
    # 收成 None → 同組其他已抓成功的 ticker 全被丟棄。
    # 改為 as_completed(全域上限)+ 每檔 result(單檔上限):
    #   1. 單檔失敗/超時 → 該 key 設 None + print 一行 log,其餘照常回傳(部分成功保留)
    #   2. 內層全域上限 = 該 job 既有 timeout - 3s,讓內層先超時,外層才來得及收部分結果
    _INNER_ITEM_TIMEOUT_S = 8     # 單檔上限(秒)
    _INNER_GLOBAL_MARGIN_S = 3    # 內層全域上限相對外層 job timeout 的提前量(秒)

    def _parallel_fetch(_mp, *, _job_timeout=30, **_kw):
        _max_w = max(1, len(_mp))
        _g_limit = max(1, _job_timeout - _INNER_GLOBAL_MARGIN_S)
        _out = {}
        _e_in = ThreadPoolExecutor(max_workers=_max_w)
        _f_in = {_e_in.submit(fetch_single, _s, **_kw): _n for _n, _s in _mp.items()}
        try:
            try:
                for _ft in as_completed(_f_in, timeout=_g_limit):
                    _n_in = _f_in[_ft]
                    try:
                        _out[_n_in] = _ft.result(timeout=_INNER_ITEM_TIMEOUT_S)
                    except Exception as _e_it:
                        # §1 Fail Loud:單檔失敗顯式設 None + 出聲,不靜默補值
                        _out[_n_in] = None
                        print(f'[並發-內層] ❌ {_n_in}: {type(_e_it).__name__}: {scrub_secrets(str(_e_it))}')
            except _TIMEOUT_EXC:
                print(f'[並發-內層] ⚠️ 全域 {_g_limit}s 超時,'
                      f'保留已完成 {len(_out)}/{len(_f_in)} 檔')
        finally:
            # 立即取消未開始任務,不等執行中的 thread(對齊外層 shutdown 寫法)
            try:
                _e_in.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                _e_in.shutdown(wait=False)  # Python < 3.9
        # 補齊未收到結果者 → 顯式 None(缺就是缺,呼叫端自行判空)
        for _ft, _n_in in _f_in.items():
            if _n_in not in _out:
                _out[_n_in] = None
                print(f'[並發-內層] ⏰ {_n_in} 未完成 → None')
        return _out

    # _job_timeouts 於下方定義;此處為 closure,實際執行(submit)時才解析 → 安全。
    def _job_intl():
        return _parallel_fetch(intl_map, _job_timeout=_job_timeouts['intl'])

    def _job_tw():
        # 9mo ≈ 195 交易日,確保 ^TWII 有足夠 bars 計算 MA120(需 120 筆)
        return _parallel_fetch(tw_map, _job_timeout=_job_timeouts['tw'], period='9mo')

    def _job_tech():
        return _parallel_fetch(tech_map, _job_timeout=_job_timeouts['tech'])

    def _job_inst():
        return fetch_institutional()

    def _job_margin():
        try:
            return fetch_margin_balance()
        except Exception as _em:
            print(f'[融資] ❌ {scrub_secrets(str(_em))}')
            return None

    def _job_adl():
        return fetch_adl(days=60, token=fm_token)

    # v18.331 (2-C):先行指標併入平行池。原 v8 因 Colab worker thread 中 requests
    # 受阻而移出池、改主流程序列呼叫(拖慢 ~15-55s);現平台為 Streamlit Cloud,
    # 池內 inst/margin/adl 等 requests job 運作正常,該平台限制已不適用。
    # import + reload 留在主執行緒(importlib.reload 非 thread-safe),worker thread
    # 內只呼叫純抓取 build_leading_fast(不碰 UI)。失敗時下游既有 fallback(保留舊
    # li_latest)兜底,最壞只是先行指標顯示舊資料,不致崩潰。
    _li_build_fn = None
    try:
        import importlib as _il_li
        from src.data.macro import leading_indicators as _li_mod
        _il_li.reload(_li_mod)
        _li_build_fn = _li_mod.build_leading_fast
        print(f'[先行指標] v={getattr(_li_mod, "LI_VERSION", "?")} token={bool(li_token)}(併池)')
    except Exception as _e_li_imp:
        print(f'[先行指標] ❌ import 失敗 {type(_e_li_imp).__name__}: {scrub_secrets(str(_e_li_imp))}')

    def _job_li():
        if _li_build_fn is None:
            return None
        return _li_build_fn(days=14, token=li_token)

    # ── 並發執行(yfinance 最慢,先丟進去)─────────────
    # [Phase 2] 輕量任務(永遠跑,~30s 內完成)
    _jobs = {
        'intl': _job_intl,
        'tw': _job_tw,
        'tech': _job_tech,
    }
    _job_timeouts = {
        'intl': 30, 'tw': 30, 'tech': 30,
    }
    # [Phase 2] 重量任務(按鈕觸發或手動 refresh 才跑)
    if load_heavy:
        _jobs.update({
            'inst': _job_inst,
            'margin': _job_margin,
            'adl': _job_adl,
            'li': _job_li,
        })
        _job_timeouts.update({
            'inst': 25,
            'margin': 25,
            'adl': 55,
            'li': 80,
        })
    _results = {}
    # [BUG FIX] as_completed global timeout = max(per-job) + 20s 餘裕
    # li job 內部 thread join(timeout=80),global timeout < 80 會 TimeoutError 崩潰
    # try/except 包住迴圈,確保其他 job 結果不因 li 超時而丟失
    # shutdown(wait=False) — 消除 `with TPE` 阻塞 7-20 分鐘的問題
    _AS_COMPLETED_TIMEOUT = max(_job_timeouts.values()) + 20
    _exc = ThreadPoolExecutor(max_workers=len(_jobs))
    _futs = {_exc.submit(fn): name for name, fn in _jobs.items()}
    try:
        try:
            for _fut in as_completed(_futs, timeout=_AS_COMPLETED_TIMEOUT):
                name = _futs[_fut]
                _t_limit = _job_timeouts.get(name, 20)
                try:
                    _results[name] = _fut.result(timeout=_t_limit)
                    print(f'[並發] ✅ {name} ({_time.time()-_t_start:.1f}s)')
                    _notify(name, True, f'{_time.time()-_t_start:.1f}s')
                except Exception as _fe:
                    _results[name] = None
                    print(f'[並發] ❌ {name}: {type(_fe).__name__}: {scrub_secrets(str(_fe))}')
                    _notify(name, False, f'{type(_fe).__name__}: {_fe}')
        except _TIMEOUT_EXC:   # v19.170:相容 Python < 3.11(見檔頭 _TIMEOUT_EXC 註解)
            print(f'[並發] ⚠️ as_completed {_AS_COMPLETED_TIMEOUT}s 超時,補救已完成結果')
            for _fut, _name in _futs.items():
                if _name not in _results:
                    if _fut.done():
                        try:
                            _results[_name] = _fut.result(timeout=1)
                            print(f'[並發] ✅ {_name} 補救成功')
                            _notify(_name, True, '補救成功')
                        except Exception as _fe2:
                            _results[_name] = None
                            _notify(_name, False,
                                    f'{type(_fe2).__name__}: {_fe2}')
                    else:
                        _results[_name] = None
                        print(f'[並發] ⏰ {_name} 確認超時')
                        _notify(_name, False,
                                f'逾時({_AS_COMPLETED_TIMEOUT}s 全域上限)')
    finally:
        # 立即取消未開始任務,不等執行中的 thread(避免 with-block wait=True 卡 240s)
        try:
            _exc.shutdown(wait=False, cancel_futures=True)
        except TypeError:
            _exc.shutdown(wait=False)  # Python < 3.9
    # 補齊所有未收到結果的 job
    for _name in _jobs:
        if _name not in _results:
            _results[_name] = None
            print(f'[並發] ⏰ {_name} 超時')
            _notify(_name, False, '未回報結果(逾時)')

    # ── 解包結果 ────────────────────────────────────────
    intl_raw = _results.get('intl') or {}
    tw_raw = _results.get('tw') or {}
    tech_raw = _results.get('tech') or {}

    _adl_debug_msg = None
    if load_heavy:
        inst_res = _results.get('inst') or (None, None)
        inst, inst_date = (inst_res if isinstance(inst_res, tuple) else (inst_res, None))
        # 如果 inst 是空的,用 FinMind TaiwanStockTotalInstitutionalInvestors 補救
        if not inst:
            print('[並發] inst 為空,用 FinMind 補救...')
            try:
                import pandas as _pd
                _start_i = (_dt.date.today() - _dt.timedelta(days=5)).strftime('%Y-%m-%d')
                _ri = bps_session.get(
                    FINMIND_API_URL,
                    # v19.170:憑證只走 header,不進 query string(避免落入 access log)
                    params={'dataset': 'TaiwanStockTotalInstitutionalInvestors',
                            'start_date': _start_i},
                    # v19.170:空 token 不送 Bearer —— 未判空時會送出
                    # `Authorization: Bearer `(空憑證),部分 gateway 直接回 400。
                    # 對齊本輪其餘 8 個改動點的寫法。
                    headers=({'Authorization': f'Bearer {fm_token}'} if fm_token else None),
                    timeout=15)
                _ji = _ri.json()
                print(f'[FinMind-Inst] status={_ji.get("status")} rows={len(_ji.get("data",[]))}')
                if _ji.get('status') == 200 and _ji.get('data'):
                    _df_i = _pd.DataFrame(_ji['data'])
                    _ld_i = _df_i['date'].max()
                    _df_i = _df_i[_df_i['date'] == _ld_i]
                    # 2026-09-27(加性,⛔ 不改下兩行的 fillna(0))[📌 DEC-075 批 1' 起 fillna(0) 已拿掉,見下方 DH-FOREIGN-FILL0]:buy / sell 欄缺席或
                    #   外資列不可解析時,下面會算出「假淨額」(缺 buy → 淨額=−sell;兩欄都缺 → 0)。
                    #   既有消費點照舊拿那個值;只把外資格標成「未觀測」給 foreign_net 燈
                    #   (→ 灰燈,⛔ 不畫假數字)。見 shared/inst_net.py。
                    # 批 Z40（客戶 Q-z24＝A' 官方口徑／Q-z25＝A）：列歸屬改走單一判定 `_fm_cat` ——
                    #   外資 ＝ 只取 Foreign_Investor（中文相容：含「外資」且非外資自營商）；
                    #   自營商 ＝ 只取 Dealer_self ＋ Dealer_Hedging（中文相容：含「自營」且不含「外資」）；
                    #   Foreign_Dealer_Self／「外資自營商」（同時含 foreign 與 dealer 子字串）明確排除於所有類別
                    #   （已含在自營商自行＋避險內；修前被 'foreign' 子字串歸進外資）。
                    def _fm_cat(_n: str):
                        if is_foreign_dealer_label(_n):
                            return None
                        if is_finmind_foreign_investor(_n) or '外資' in _n:
                            return '外資'
                        if 'investment_trust' in _n.lower() or '投信' in _n:
                            return '投信'
                        if is_finmind_dealer(_n) or ('自營' in _n and '外資' not in _n):
                            return '自營'
                        return None
                    _fm_cats = _df_i['name'].astype(str).map(_fm_cat)
                    _fm_fd_n = int(_df_i['name'].astype(str).map(is_foreign_dealer_label).sum())
                    if _fm_fd_n:
                        print(f'[FinMind-Inst] 略過外資自營商 {_fm_fd_n} 列（官方口徑：已含在自營商自行＋避險內，不另計）')
                    _fm_foreign_rows = _fm_cats == '外資'
                    # 批 Z36（Q-z20，客戶 2026-10-10 核准 A）：投信／自營商比照外資記「未觀測」——
                    #   列歸屬與下方迴圈同序（外資優先 → 投信 → 自營），buy／sell 不可解析即不是觀測值
                    #   （⛔ 仍不改下兩行 fillna(0)；既有消費點照舊，只有讀旗標的消費點改走缺值路徑）。
                    _fm_trust_rows = _fm_cats == '投信'
                    _fm_dealer_rows = _fm_cats == '自營'
                    if 'buy' in _df_i.columns and 'sell' in _df_i.columns:
                        _fm_bad_rows = (_pd.to_numeric(_df_i['buy'], errors='coerce').isna()
                                        | _pd.to_numeric(_df_i['sell'], errors='coerce').isna())
                        _fm_foreign_unobserved = bool((_fm_bad_rows & _fm_foreign_rows).any())
                        _fm_trust_unobserved = bool((_fm_bad_rows & _fm_trust_rows).any())
                        _fm_dealer_unobserved = bool((_fm_bad_rows & _fm_dealer_rows).any())
                    else:
                        _fm_foreign_unobserved = bool(_fm_foreign_rows.any())
                        _fm_trust_unobserved = bool(_fm_trust_rows.any())
                        _fm_dealer_unobserved = bool(_fm_dealer_rows.any())
                    # ── DH-FOREIGN-FILL0（DEC-075 批 1'，客戶 2026-10-23「外資缺值不得補 0」；行為變更，
                    #    有意識的修改，⛔ 不是漏刪）──────────────────────────────────────────────
                    # ~~_df_i['buy'] = _pd.to_numeric(_df_i.get('buy', 0), errors='coerce').fillna(0)~~
                    # ~~_df_i['sell'] = _pd.to_numeric(_df_i.get('sell', 0), errors='coerce').fillna(0)~~
                    # 舊寫法把缺值補 0 再相減 ⇒ 缺 buy 時淨額＝−sell（可達 ±數百億的假觀測）；上方旗標
                    # 只讓讀旗標的消費點避開，沒讀旗標的消費點照樣拿到假數字（§1）。
                    # 現行：buy／sell 缺欄或不可解析 ⇒ 該列淨額 NaN；某類別任一列 NaN ⇒ 該類別 net=None
                    # （顯式缺值，旗標照舊 —— `unobserved_net` 判斷式與上方完全相同）。觀測值逐位不變。
                    # 整欄缺席（回應形狀不對）⇒ 補救放棄、inst 維持空（與修前同一個結果 —— 修前是
                    #   `_df_i.get('buy', 0)` 回純量 0 → `.fillna` AttributeError 意外落入 except；
                    #   現在明講原因，不靠意外）。
                    if 'buy' not in _df_i.columns or 'sell' not in _df_i.columns:
                        raise ValueError('FinMind 回應缺 buy／sell 欄 → 補救放棄（不推淨額）')
                    _df_i['buy'] = _pd.to_numeric(_df_i['buy'], errors='coerce')
                    _df_i['sell'] = _pd.to_numeric(_df_i['sell'], errors='coerce')
                    _df_i['_net'] = ((_df_i['buy'] - _df_i['sell']) / TWD_PER_YI).round(2)  # 元 → 億(§4.1)；缺值 → NaN

                    def _fm_add(_prev, _v):
                        """類別加總：任一列缺值（NaN／None）⇒ 整類 None（⛔ 不以 0 頂替、不跳過該列）。"""
                        if _prev is None or _v is None or _v != _v:
                            return None
                        return round(_prev + _v, 2)
                    # FinMind name 欄為英文 key(Foreign_Investor / Investment_Trust / Dealer_*)
                    # 與 tw_macro.py:151 / hot_money.py:157 一致採英文匹配,中文為向下相容
                    inst = {}
                    for _cat, _net in zip(_fm_cats, _df_i['_net']):
                        if _cat == '外資':
                            inst.setdefault('_f', 0)
                            inst['_f'] = _fm_add(inst['_f'], _net)
                        elif _cat == '投信':
                            inst['投信'] = {'net': (None if _net != _net else _net)}
                        elif _cat == '自營':
                            inst.setdefault('_d', 0)
                            inst['_d'] = _fm_add(inst['_d'], _net)
                    if '_f' in inst:
                        inst['外資及陸資'] = {'net': inst.pop('_f')}
                    if '_d' in inst:
                        inst['自營商'] = {'net': inst.pop('_d')}
                    if _fm_foreign_unobserved and '外資及陸資' in inst:
                        # DH-FOREIGN-FILL0：~~淨額為 fillna(0) 推出的假值~~ → 淨額為缺值（None）
                        print('[FinMind-Inst] ⚠️ 外資列 buy/sell 缺值 → 外資淨額為缺值（None，'
                              '不補 0）;foreign_net 燈與讀旗標的消費點走缺值路徑')
                    inst = InstNetDict(
                        inst, unobserved_net=(('外資及陸資',)
                                              if (_fm_foreign_unobserved and '外資及陸資' in inst)
                                              else ())
                        # 批 Z36（Q-z20）：投信／自營商 buy／sell 缺值 ⇒ 淨額為 fillna(0) 推出的假值，同樣標未觀測
                        + tuple(_k for _k, _u in (('投信', _fm_trust_unobserved),
                                                  ('自營商', _fm_dealer_unobserved))
                                if _u and _k in inst))
                    inst_date = _ld_i
                    print(f'[FinMind-Inst] ✅ {inst}')
            except Exception as _ei:
                print(f'[FinMind-Inst] ❌ {scrub_secrets(str(_ei))}')
        # ── v19.175 P0:回傳契約收斂 —— inst 一律是 dict ────────────────────
        # 本函式 docstring 宣告 `'inst': dict`,但上面
        # `inst_res = _results.get('inst') or (None, None)` 在 inst job 逾時
        # (25s)或例外時會讓 `inst = None`;FinMind rescue 若也沒補到(quota 用罄 /
        # status != 200 → 不拋例外、只印 log),None 就會被 tab_macro 原樣寫進
        # `session_state['cl_data']['inst']`,再由
        # `macro_helpers.calc_traffic_light` 做 `for k in _inst` →
        # `TypeError: 'NoneType' object is not iterable`,炸掉整個「🌍 總經」分頁。
        #
        # §1:{} 與 None 同樣表示「這份資料沒拿到」,下游(calc_traffic_light 的
        # `_conf_sources` / section_chips 的 `if inst:`)本來就以 falsy 判缺;
        # 這裡只是讓**型別符合宣告的契約**,失敗本身照樣大聲 log,不靜默補值。
        if not isinstance(inst, dict):
            print(f'[並發] ❌ inst 全敗(TWSE BFI82U 逾時/例外 + FinMind rescue 未補到),'
                  f'原值={inst!r} → 統一回空 dict;下游會把「外資買賣超(三大法人)」'
                  f'列為缺失來源並壓低信心分數')
            inst = {}
        margin = _results.get('margin')
        df_adl_raw = _results.get('adl')
        if df_adl_raw is None:
            _adl_debug_msg = ('來源均無回應(yfinance + TWSE MI_INDEX),'
                              '詳見 Colab [ADL] 輸出')
        df_li_a = _results.get('li')
        if df_li_a is not None and not (hasattr(df_li_a, 'empty') and df_li_a.empty):
            print(f'[先行指標] ✅ 併池成功 {len(df_li_a)} 筆')
        else:
            print('[先行指標] ⚠️ 併池回空/None — 下游保留舊快取')
    else:
        # 冷啟動跳過重資料:沿用 prev_cl_data 或 None
        inst = prev_cl_data.get('inst') or {}
        inst_date = prev_cl_data.get('inst_date')
        margin = prev_cl_data.get('margin')
        df_adl_raw = prev_cl_data.get('adl')
        df_li_a = None  # caller 自行從 session_state.get('li_latest') 取
        print('[Phase 2] 冷啟動跳過 inst/margin/adl/li(按鈕載入)')

    _elapsed_s = _time.time() - _t_start
    print(f'[並發] 🎉 全部完成 共 {_elapsed_s:.1f}s')

    return {
        'intl_raw': intl_raw,
        'tw_raw': tw_raw,
        'tech_raw': tech_raw,
        'inst': inst,
        'inst_date': inst_date,
        'margin': margin,
        'df_adl_raw': df_adl_raw,
        'df_li_a': df_li_a,
        'adl_debug_msg': _adl_debug_msg,
        'elapsed_s': _elapsed_s,
    }
