#!/usr/bin/env python3
"""scripts/update_macro_forward_test.py — 總經燈號每日 headless 落地(cron CLI)。

為什麼有這支
------------
2026-08-19 實測發現:`calc_traffic_light` 的輸出(燈號 / 健康分 / 信心分數)
**從來沒有離開過瀏覽器 session**。每天算一次、渲染、消失。於是「紅燈準不準」
在本 repo 從來沒有樣本外證據,而唯一能離線重算的
`scripts/calibrate_macro_traffic.py` 是**重建版**,實測至少兩處與線上系統性不同
(`conf` 恆 60 vs 可達 100;`m1b_m2_prev` 有真值 vs 恆 None)。

本腳本補上那條缺的 headless 入口。

刻意的設計:**呼叫與畫面完全同一組 L3 函式**
-------------------------------------------
`fetch_macro_bundle` / `compute_and_store_jingqi` /
`compute_and_apply_market_assessment` / `calc_traffic_light` 全部照原樣呼叫,
**一行公式都不重寫**。streamlit 的 `st.session_state` 在無 runtime 的 bare
模式可正常讀寫(實測),所以那幾個「會寫 session_state」的 L3 函式在這裡照用。

這一點是本腳本最重要的性質:任何「為了 headless 而另寫一份簡化版計算」的做法,
都會製造第二份真相,而第二份真相正是這整件事要解決的問題(見上一段)。
⇒ **維護守則:未來若這裡開始出現 `if headless:` 分支或自算公式,就是走錯了。**

§1 Fail Loud:
- 資料全敗 / 燈號算不出來 → **exit 0 且不寫列**(不落空殼;空殼會被日後統計
  當成一個真實觀測)。exit 0 而非 1 —— 休市日走的是同一條路,不該讓 cron 紅燈。
- 部分腿缺 → 照樣寫列並記 `missing_sources`(缺失本身就是要驗的東西之一)。
- **取不到 ^TWII 收盤或其交易日 → 不寫列、exit 1**(2026-10-15 C-1)。
  沒有觀測日就沒有唯一鍵,也無法對帳;修前因欄名大小寫(L1 契約是小寫 `close`,
  本檔卻只認 `Close`)34 列全數 twii_close / inputs_as_of 為 None 卻只 warn 不擋。

§2.3 對齊(2026-10-15 C-2,schema v2):列的 `date` = **本輪實抓 ^TWII 最後一根
K 棒的交易日**(= `inputs_as_of`),不是執行當下日期。cron 名義 TW 17:40,實測常延遲
到台北午夜後 —— 修前以 `now()` 當 date,日期偏一天、週末/假日也生列,且同 date
後寫者勝吃掉了真實觀測。`captured_at` 仍是實際執行時刻(provenance)。
同觀測日已存在 → store 保留既有那筆(休市日重跑 = 同一根 K 棒 = 不新增)。

用法::

    python scripts/update_macro_forward_test.py            # 寫入本輪實抓的觀測日
    python scripts/update_macro_forward_test.py --dry-run  # 只印不寫
    python scripts/update_macro_forward_test.py --date 2026-08-18  # 斷言觀測日,不符即失敗
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.secret_scrub import scrub_secrets  # noqa: E402  (A-6：例外輸出一律先洗金鑰／URL query)

_TW = timezone(timedelta(hours=8))


def _now_tw() -> datetime:
    """執行當下(TW)。抽成函式只為讓測試能注入跨午夜 / 週末時刻。"""
    return datetime.now(_TW)


def _emit_github_output(observation_date: str) -> None:
    """在 GitHub Actions 下把觀測日交給下一步(commit message 用);非 Actions 環境 no-op。"""
    _gh = os.environ.get('GITHUB_OUTPUT')
    if not _gh:
        return
    try:
        with open(_gh, 'a', encoding='utf-8') as _f:
            _f.write(f'observation_date={observation_date}\n')
    except OSError as _e:
        print(f'[macro_fwd] GITHUB_OUTPUT 寫入失敗({type(_e).__name__}),commit 訊息退回 runner 日期')


def _git_sha() -> str:
    """短 commit sha;取不到回 ''(不編造)。"""
    try:
        out = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'],
                             capture_output=True, text=True, timeout=10,
                             cwd=str(Path(__file__).resolve().parents[1]))
        return out.stdout.strip() if out.returncode == 0 else ''
    except Exception as _e:  # noqa: BLE001
        print(f'[macro_fwd] git sha 取不到({type(_e).__name__}),留空')
        return ''


def _fetch_live_bundle(fm_token: str) -> dict:
    """跑與畫面同一條抓取鏈,回 `fetch_macro_bundle` 的 bundle。"""
    from src.services.daily_checklist import INTL_MAP, TECH_MAP, TW_MAP
    from src.services.macro_fetch_orchestrator import fetch_macro_bundle
    from src.data.daily.daily_data_fetchers import (
        fetch_adl, fetch_institutional, fetch_margin_balance, fetch_single,
    )
    return fetch_macro_bundle(
        load_heavy=True,            # cron 一定抓重資料(沒有暖 session 可沿用)
        prev_cl_data={},
        fm_token=fm_token,
        li_token=fm_token,
        intl_map=INTL_MAP, tw_map=TW_MAP, tech_map=TECH_MAP,
        fetch_single=fetch_single,
        fetch_institutional=fetch_institutional,
        fetch_margin_balance=fetch_margin_balance,
        fetch_adl=fetch_adl,
    )


def _twii_close_and_asof(tw_raw: dict):
    """從 bundle 的 tw_raw 取 ^TWII 收盤 + 該筆的交易日('YYYY-MM-DD')。

    收盤欄**大小寫不敏感**(C-1):L1 `_fetch_single_cached` 的契約是小寫 `close`
    (全站依賴,不改 fetcher);舊資料 / 其他路徑可能是 `Close`。兩者都有時取小寫。

    取不到 → (None, None) 並 print 原因。**不猜、不用前一日頂替** —— caller 據此
    fail loud(不寫列、exit 1)。
    """
    import pandas as pd

    df = (tw_raw or {}).get('台股加權指數')
    try:
        if df is None or getattr(df, 'empty', True):
            print('[macro_fwd] ^TWII 無資料(tw_raw 缺「台股加權指數」或為空)')
            return None, None
        _cols = list(df.columns)
        _col = 'close' if 'close' in _cols else next(
            (c for c in _cols if str(c).lower() == 'close'), None)
        if _col is None:
            print(f'[macro_fwd] ^TWII 無收盤欄(大小寫不敏感找 close 失敗):欄位={_cols}')
            return None, None
        s = pd.to_numeric(df[_col], errors='coerce')
        s.index = pd.DatetimeIndex(pd.to_datetime(df.index))
        _s_pre_na = s
        s = s.dropna().sort_index()
        # C1(DEC-077 第 2 點):只記清掉幾筆／哪幾天(清 0 筆不印);收盤與觀測日不變。
        from shared.na_drop_log import log_na_drop
        log_na_drop(_s_pre_na, s, tag='macro_fwd/_twii_close_and_asof', series=f'^TWII:{_col}')
        if s.empty:
            print('[macro_fwd] ^TWII 收盤欄全為 NaN')
            return None, None
        _asof = s.index[-1]
        if pd.isna(_asof):
            print('[macro_fwd] ^TWII 最後一根 K 棒日期為 NaT')
            return None, None
        return float(s.iloc[-1]), _asof.strftime('%Y-%m-%d')
    except Exception as _e:  # noqa: BLE001
        print(f'[macro_fwd] twii 收盤解析失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}')
        return None, None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='總經燈號每日 headless 落地')
    ap.add_argument('--date', default='', help="交易日 YYYY-MM-DD(留空 = 今天 TW)")
    ap.add_argument('--dry-run', action='store_true', help='只印不寫檔')
    args = ap.parse_args(argv)

    import streamlit as st
    from src.compute.macro import calc_traffic_light
    from shared.macro_forward_test_schema import DATE_SOURCE_LIVE
    from src.compute.macro.macro_forward_test import (
        build_signal_row, compute_ruleset_hash, leg_as_of_from_inputs, session_has_closed,
    )
    import src.data.macro.macro_fwd_test_store as _store
    from src.services.jingqi_calc import compute_and_store_jingqi
    from src.services.market_assessment_apply import compute_and_apply_market_assessment

    _now = _now_tw()
    _want = args.date.strip()
    _run_tag = _want or f'run@{_now.strftime("%Y-%m-%d %H:%M")}'

    from src.config import get_finmind_token
    _fm = get_finmind_token() or os.environ.get('FINMIND_TOKEN', '')
    if not _fm:
        print('[macro_fwd] ⚠️ 無 FinMind token —— 先行指標與外資 rescue 會缺,'
              '仍繼續(缺失會記進 missing_sources)')

    try:
        bundle = _fetch_live_bundle(_fm)
    except Exception as _e:  # noqa: BLE001
        print(f'[macro_fwd] ❌ 抓取鏈整條失敗:{type(_e).__name__}: {scrub_secrets(str(_e))}')
        print(scrub_secrets(traceback.format_exc()), file=sys.stderr)
        return 0                       # 不寫列、不讓 cron 紅燈

    tw_raw = bundle.get('tw_raw') or {}
    inst = bundle.get('inst') or {}
    df_adl = bundle.get('df_adl_raw')
    df_li = bundle.get('df_li_a')

    # ── 走與畫面同一組 L3(它們寫 session_state,bare 模式可用)──────────
    st.session_state['cl_data'] = dict(
        intl=bundle.get('intl_raw'), tw=tw_raw, tech=bundle.get('tech_raw'),
        inst=inst, inst_date=bundle.get('inst_date'), margin=bundle.get('margin'),
        adl=df_adl)
    if df_adl is not None:
        compute_and_store_jingqi(df_adl)
    compute_and_apply_market_assessment(
        inst=inst, tw_raw=tw_raw, margin=bundle.get('margin'), df_adl=df_adl)

    tl = calc_traffic_light(
        st.session_state.get('mkt_info') or {},
        st.session_state.get('jingqi_info') or {},
        st.session_state.get('cl_data') or {},
        df_li,
    )
    if not tl:
        print(f'[macro_fwd] {_run_tag} 三來源全空 → 不寫列(§1 不落空殼)')
        return 0

    # ── C-1/C-2:觀測日 = 實抓 ^TWII 最後一根 K 棒交易日;取不到就 fail loud ──
    _close, _asof = _twii_close_and_asof(tw_raw)
    if _close is None or _asof is None:
        print(f'[macro_fwd] ❌ {_run_tag} 取不到 ^TWII 收盤/交易日 → 無觀測日、無法對帳,'
              f'不寫列(exit 1)')
        return 1
    if datetime.strptime(_asof, '%Y-%m-%d').weekday() >= 5:
        # 實測 data_cache/twii_ohlcv.parquet 的 git 史曾出現 2026-09-20(週日)一根 Yahoo K 棒。
        print(f'[macro_fwd] ❌ ^TWII 最後一根 K 棒落在週末 {_asof}(上游異常 K 棒)→ 不寫列(exit 1)')
        return 1
    if not session_has_closed(_asof, _now):
        print(f'[macro_fwd] ❌ ^TWII 最後一根 K 棒 {_asof} 在 {_now.isoformat(timespec="seconds")} '
              f'尚未收盤(盤中值不是觀測)→ 不寫列(exit 1)')
        return 1
    if _want and _want != _asof:
        print(f'[macro_fwd] ❌ --date {_want} 與實抓觀測日 {_asof} 不符 —— 本腳本只能記錄'
              f'「本輪實抓到的那一天」,不能回填別天 → 不寫列(exit 1)')
        return 1
    _date = _asof
    # C1 DH-C1-FWD-LEG-ASOF(DEC-077 第 2 點):各輸入腿資料日 —— 純觀測,只寫進帳本四欄,
    #   ⛔ 不參與任何判斷(上方所有提早結束檢查都已跑完)。函式本身每腿各自 try、不拋例外;
    #   這裡再包一層:萬一整支失敗,四欄給 None、照樣寫列(觀測欄不得擋下帳本)。
    try:
        _leg_as_of = leg_as_of_from_inputs(
            mkt_info=st.session_state.get('mkt_info') or {},
            inst=inst, inst_date=bundle.get('inst_date'),
            df_adl=df_adl, li_latest=df_li)
    except Exception as _e_leg:  # noqa: BLE001 — 說出來;四欄 None,不影響其餘欄位與是否寫列
        print(f'[macro_fwd] ⚠️ 各腿資料日取不到({type(_e_leg).__name__}: {scrub_secrets(str(_e_leg))})→ 四欄記 None,照常寫列')
        _leg_as_of = None
    row = build_signal_row(
        tl, date=_date, captured_at=_now.isoformat(timespec='seconds'),
        twii_close=_close, inputs_as_of=_asof,
        git_sha=_git_sha(), ruleset_hash=compute_ruleset_hash(),
        date_source=DATE_SOURCE_LIVE,
        leg_as_of=_leg_as_of,
    )
    print(f"[macro_fwd] {_date} {row['icon']} {row['label']} | "
          f"health={row['health']} score={row['score']}/{row['max_score']} "
          f"conf={row['conf']}% | twii={row['twii_close']} as_of={row['inputs_as_of']} "
          f"| ruleset={row['ruleset_hash']}")
    if row['missing_sources']:
        print(f"[macro_fwd] 缺失來源:{row['missing_sources']}")

    if args.dry_run:
        print('[macro_fwd] --dry-run:不寫檔')
        return 0
    n = _store.append_signals([row])
    if n:
        print(f'[macro_fwd] ✅ 寫入 {n} 列 → {_store.MACRO_FWD_TEST_PATH}')
        _emit_github_output(_date)
    else:
        print(f'[macro_fwd] 觀測日 {_date} 已有列 → 保留既有、本輪不寫(休市日 / 重跑屬正常)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
