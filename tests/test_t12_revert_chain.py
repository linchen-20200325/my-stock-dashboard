"""tests/test_t12_revert_chain.py — T12（ETF 折溢價路徑 0／A 驗資料日、_PREV_BD 改台北日、回傳 source）的還原鏈新頭節。

`src/compute/etf/etf_calc.py` 被 #1208 PR2 鏈以「新寫法 → 舊寫法」錨點還原成基底 sha256；T12 改動落在其範圍內，
故在鏈頭**往前再接一節**：`i1208pr2_revert_for` 開頭先呼叫本節 `t12_revert_for`（比照既有 s4／a6 作法）。
⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip。有意識的接鏈，不是漏改。

基底 ＝ T12 開工前的 origin/main（`git show origin/main:src/compute/etf/etf_calc.py | sha256sum` 實算後寫死，測試不依賴 git）。
還原組由 difflib 逐區塊產生（每個 new 片段在現行檔恰 1 次、在基底 0 次）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

T12_BASE_SHA = {'src/compute/etf/etf_calc.py': 'd0e082d137af31ffc9d20b18efdcfd5102bee3def1d5555e9844ef0e22eca154'}

T12_REVERT_PAIRS = {'src/compute/etf/etf_calc.py': (
('# v18.358 PR-R1 §8.2 A7 修:原 `import yfinance as yf` 為 L2 違規(L2 不得 HTTP I/O)。\n# yfinance 唯一用途(compute_etf_peer_ranking L587)已抽至 etf_fetch.fetch_etf_peer_history(L1)。\nfrom datetime import date, timedelta\n\nfrom src.data.etf import (\n',
 '# v18.358 PR-R1 §8.2 A7 修:原 `import yfinance as yf` 為 L2 違規(L2 不得 HTTP I/O)。\n# yfinance 唯一用途(compute_etf_peer_ranking L587)已抽至 etf_fetch.fetch_etf_peer_history(L1)。\nfrom datetime import timedelta\n\nfrom src.data.etf import (\n'),
('\n\ndef _tpe_today() -> "date":\n    """台北今日（SSOT：shared.macro_compute.tw_now，aware UTC+8）。\n\n    T12-e：原 `date.today()` 取容器本地（雲端＝UTC）日期，UTC 16:00–24:00（台北隔日 00:00–08:00）\n    會讓 `_PREV_BD` 落後一天 → 停在前一營業日的資料被放行。測試以 monkeypatch 本函式注入。\n    """\n    from shared.macro_compute import tw_now as _tw_now\n    return _tw_now().date()\n\n\ndef _parse_data_date(v) -> "date | None":\n    """把 \'YYYY/MM/DD\'、\'YYYYMMDD\'、\'YYYY-MM-DD\'、date/Timestamp 解析成 date；無法解析 → None（不猜）。"""\n    import datetime as _dt\n    import pandas as _pd\n    if v is None:\n        return None\n    try:\n        if isinstance(v, _pd.Timestamp):\n            return None if _pd.isna(v) else v.date()\n        if isinstance(v, _dt.datetime):\n            return v.date()\n        if isinstance(v, _dt.date):\n            return v\n        _t = str(v).strip()\n        if not _t:\n            return None\n        for _f in (\'%Y/%m/%d\', \'%Y%m%d\', \'%Y-%m-%d\'):\n            try:\n                return _dt.datetime.strptime(_t[:10] if _f != \'%Y%m%d\' else _t[:8], _f).date()\n            except ValueError:\n                continue\n    except Exception:  # noqa: BLE001 — 日期無法解析 = 未知，呼叫端 fail loud\n        return None\n    return None\n\n\n#: `calc_premium_discount(..., failed=)` 寫入的鍵（本函式自己的 `except` 接到例外時）。\nPREMIUM_CALC_FAILED_KEY = "premium"\n',
 '\n\n#: `calc_premium_discount(..., failed=)` 寫入的鍵（本函式自己的 `except` 接到例外時）。\nPREMIUM_CALC_FAILED_KEY = "premium"\n'),
('            _d2 -= _dt_prem.timedelta(days=1)\n        return _d2\n    _TODAY_TPE = _tpe_today()\n    _PREV_BD = _prev_business_day(_TODAY_TPE)\n\n    def _src_kv(_src):\n        """T12-a：純新增鍵 source（來源標示）；無值不寫（不猜）。"""\n        _t = str(_src).strip() if _src is not None else \'\'\n        return {\'source\': _t} if _t and _t.lower() not in (\'nan\', \'none\') else {}\n\n    def _src_for_date(_hist, _d):\n        """nav 歷史 df 的 source 欄：取日期 == _d 的列，無則最後一列；欄不存在 → {}。"""\n        try:\n            if \'source\' not in _hist.columns:\n                return {}\n            _dd = _pd_prem.to_datetime(_hist[\'date\'], errors=\'coerce\').dt.date\n            _m = _hist[_dd == _d]\n            _row = _m.iloc[-1] if not _m.empty else _hist.iloc[-1]\n            return _src_kv(_row.get(\'source\'))\n        except Exception:  # noqa: BLE001 — 來源標示失敗不得影響折溢價本身\n            return {}\n\n    _stale_payload = {\'nav\': None, \'price\': None, \'premium_pct\': None,\n',
 "            _d2 -= _dt_prem.timedelta(days=1)\n        return _d2\n    _PREV_BD = _prev_business_day(_dt_prem.date.today())\n\n    _stale_payload = {'nav': None, 'price': None, 'premium_pct': None,\n"),
('            if _off and _off.get(\'premium_pct\') is not None:\n                _pv = float(_off[\'premium_pct\'])\n                # T12-c：官方值必須帶可解析的資料日；缺/壞日期 → 不得當現值（落到既有 NAV 鏈）。\n                _d0 = _parse_data_date(_off.get(\'data_date\'))\n                if _d0 is None or _d0 > _TODAY_TPE:\n                    # 缺／壞日期，或資料日在台北今日之後（未來日不可能是現值）→ 不採用，走 NAV 鏈\n                    print(f\'[折溢價-中繼站/日期不可用] {ticker}: data_date={_off.get("data_date")!r} → 不採用，走 NAV 鏈\')\n                elif _d0 < _PREV_BD:  # 與路徑 B G3 同規則：資料日早於前一營業日 → stale\n                    print(f\'[折溢價-中繼站/stale-G3] {ticker}: data_date={_d0} < prev BD {_PREV_BD}\')\n                    return {**_stale_payload, \'nav_date\': _d0, \'stale_reason\': \'data_date_old\',\n                            **_src_kv(_off.get(\'source\'))}\n                elif abs(_pv) > _PREM_MAX:  # 官方值仍超合理上限 → 疑資料未更新,§1 寧缺勿假\n                    print(f\'[折溢價-中繼站/stale] {ticker}: prem={_pv}% > ±{_PREM_MAX}%\')\n                    return {**_stale_payload, \'stale_reason\': \'nav_value_stale\',\n                            \'premium_raw\': round(_pv, 2), \'prem_max\': _PREM_MAX,\n                            \'nav\': _off.get(\'nav\'), \'price\': _off.get(\'price\'),\n                            **_src_kv(_off.get(\'source\'))}\n                else:\n                    print(f"[折溢價-中繼站] {ticker}: nav={_off.get(\'nav\')} prem={_pv}% "\n                          \'(TWSE官方 via 家用台灣 IP)\')\n                    return {\'nav\': _off.get(\'nav\'), \'price\': _off.get(\'price\'),\n                            \'premium_pct\': _pv, \'warning\': _pv > 1.0,\n                            \'data_date\': _off[\'data_date\'],\n                            **_src_kv(_off.get(\'source\'))}\n\n            _nav_hist = fetch_etf_nav_history(ticker, days=10)\n',
 '            if _off and _off.get(\'premium_pct\') is not None:\n                _pv = float(_off[\'premium_pct\'])\n                if abs(_pv) > _PREM_MAX:  # 官方值仍超合理上限 → 疑資料未更新,§1 寧缺勿假\n                    print(f\'[折溢價-中繼站/stale] {ticker}: prem={_pv}% > ±{_PREM_MAX}%\')\n                    return {**_stale_payload, \'stale_reason\': \'nav_value_stale\',\n                            \'premium_raw\': round(_pv, 2), \'prem_max\': _PREM_MAX,\n                            \'nav\': _off.get(\'nav\'), \'price\': _off.get(\'price\')}\n                print(f"[折溢價-中繼站] {ticker}: nav={_off.get(\'nav\')} prem={_pv}% "\n                      \'(TWSE官方 via 家用台灣 IP)\')\n                _ret0 = {\'nav\': _off.get(\'nav\'), \'price\': _off.get(\'price\'),\n                         \'premium_pct\': _pv, \'warning\': _pv > 1.0}\n                if _off.get(\'data_date\'):\n                    _ret0[\'data_date\'] = _off[\'data_date\']\n                return _ret0\n\n            _nav_hist = fetch_etf_nav_history(ticker, days=10)\n'),
("                    _prem_val = _last.get('premium_pct')\n                    _price_val = _last.get('price', None)\n                    # T12-b：取該列日期；缺/壞日期 → 無法證明新鮮，不採用（落到路徑 B；B 若同樣解析不了日期會拋例外，\n                    # 由外層 except 接成 N/A＝Fail Loud，不編值）。\n                    _dA = _parse_data_date(_last.get('date', None))\n                    if _dA is not None and _dA > _TODAY_TPE:\n                        _dA = None   # 未來日不可能是現值 → 同缺日期：不採用，落路徑 B\n                    if (_prem_val is not None and not _pd_prem.isna(_prem_val)\n                            and _dA is not None and _dA < _PREV_BD):\n                        print(f'[折溢價-A/stale-G3] {ticker}: 列日期={_dA} < prev BD {_PREV_BD}')\n                        return {**_stale_payload, 'nav_date': _dA, 'stale_reason': 'data_date_old',\n                                **_src_for_date(_nav_hist, _dA)}\n                    if (_prem_val is not None and not _pd_prem.isna(_prem_val)\n                            and _dA is not None):\n                        _pv = float(_prem_val)\n                        # v18.442:上限守門員擴及被動式(原僅 _is_active_etf)。>門檻視為\n",
 "                    _prem_val = _last.get('premium_pct')\n                    _price_val = _last.get('price', None)\n                    if _prem_val is not None and not _pd_prem.isna(_prem_val):\n                        _pv = float(_prem_val)\n                        # v18.442:上限守門員擴及被動式(原僅 _is_active_etf)。>門檻視為\n"),
("                        print(f'[折溢價-A] {ticker}: nav={_latest_nav} prem={_pv}% (TWSE直讀)')\n                        return {'nav': _latest_nav, 'price': round(_pr, 4),\n                                'premium_pct': _pv, 'warning': _pv > 1.0,\n                                'data_date': _dA, **_src_for_date(_nav_hist, _dA)}\n\n                # ── 路徑B：FinMind NAV history + df Same-Date Inner Join ──\n",
 "                        print(f'[折溢價-A] {ticker}: nav={_latest_nav} prem={_pv}% (TWSE直讀)')\n                        return {'nav': _latest_nav, 'price': round(_pr, 4),\n                                'premium_pct': _pv, 'warning': _pv > 1.0}\n\n                # ── 路徑B：FinMind NAV history + df Same-Date Inner Join ──\n"),
("                                    'price_date': _price_latest.date()}\n                        # G3：雙源同步落後 — NAV 早於前一交易日，配對 OK 但整體資料過時\n                        if _nav_d_only < _PREV_BD or _nav_d_only > _TODAY_TPE:\n                            _why = (f'> 台北今日 {_TODAY_TPE}（未來日）' if _nav_d_only > _TODAY_TPE\n                                    else f'< prev BD {_PREV_BD}')\n                            print(f'[折溢價-B/stale-G3] {ticker}: NAV={_nav_d_only} {_why}')\n                            return {**_stale_payload, 'nav_date': _nav_d_only,\n                                    'price_date': _price_latest.date()}\n",
 "                                    'price_date': _price_latest.date()}\n                        # G3：雙源同步落後 — NAV 早於前一交易日，配對 OK 但整體資料過時\n                        if _nav_d_only < _PREV_BD:\n                            print(f'[折溢價-B/stale-G3] {ticker}: NAV={_nav_d_only} < prev BD {_PREV_BD}')\n                            return {**_stale_payload, 'nav_date': _nav_d_only,\n                                    'price_date': _price_latest.date()}\n"),
("                        return {'nav': _nav_v, 'price': _pr_v,\n                                'premium_pct': _prem, 'warning': _prem > 1.0,\n                                'data_date': _nav_d_only,\n                                **_src_for_date(_nav_hist, _nav_d_only)}\n                    else:\n                        # 假日/連假兜底：即時來源(goodinfo/TWSE)常只回一筆淨值，\n",
 "                        return {'nav': _nav_v, 'price': _pr_v,\n                                'premium_pct': _prem, 'warning': _prem > 1.0,\n                                'data_date': _nav_d_only}\n                    else:\n                        # 假日/連假兜底：即時來源(goodinfo/TWSE)常只回一筆淨值，\n"),
("                                    'price_date': _price_last_d.date()}\n                        _gap = abs((_price_last_d - _nav_last_d).days)\n                        if _nav_last_d.date() > _TODAY_TPE:   # 未來日 NAV 不可能是現值 → stale\n                            print(f'[折溢價-B2/stale-future] {ticker}: NAV日 {_nav_last_d.date()} > 台北今日 {_TODAY_TPE}')\n                            return {**_stale_payload, 'nav_date': _nav_last_d.date(),\n                                    'price_date': _price_last_d.date()}\n                        if _gap <= 4:\n                            _nav_v = float(_nav_df['nav'].iloc[-1])\n",
 "                                    'price_date': _price_last_d.date()}\n                        _gap = abs((_price_last_d - _nav_last_d).days)\n                        if _gap <= 4:\n                            _nav_v = float(_nav_df['nav'].iloc[-1])\n"),
("                                    'premium_pct': _prem, 'warning': _prem > 1.0,\n                                    'data_date': _dd, 'nav_date': _nav_last_d.date(),\n                                    'price_date': _price_last_d.date(),\n                                    **_src_for_date(_nav_hist, _nav_last_d.date())}\n                        print(f'[折溢價-B2] {ticker}: nav日與價日落差 {_gap}d >4，不配對')\n\n",
 "                                    'premium_pct': _prem, 'warning': _prem > 1.0,\n                                    'data_date': _dd, 'nav_date': _nav_last_d.date(),\n                                    'price_date': _price_last_d.date()}\n                        print(f'[折溢價-B2] {ticker}: nav日與價日落差 {_gap}d >4，不配對')\n\n"),
)}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def t12_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回 T12 之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    pairs = T12_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code          # 已被換回
    assert all(c == 1 for c in counts), (
        f"{rel} T12 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_t12_revert_is_exact_base_source():
    assert set(T12_REVERT_PAIRS) == set(T12_BASE_SHA)
    for rel in sorted(T12_REVERT_PAIRS):
        code = t12_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == T12_BASE_SHA[rel], rel


def test_t12_revert_is_idempotent():
    for rel in sorted(T12_REVERT_PAIRS):
        once = t12_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert t12_revert_for(rel, once) == once, rel
