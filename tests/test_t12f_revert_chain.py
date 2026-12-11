"""tests/test_t12f_revert_chain.py — T12-f（官方折溢價暫時性失敗不入快取）的還原鏈新頭節。

`src/data/etf/etf_fetch.py` 被 #1208 PR2 鏈以「新寫法 → 舊寫法」錨點還原成基底 sha256；T12 改動落在其範圍內，
故在鏈頭**往前再接一節**：`i1208pr2_revert_for` 開頭先呼叫本節 `t12f_revert_for`（比照既有 s4／a6 作法）。
⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip。有意識的接鏈，不是漏改。

基底 ＝ T12-f 開工前的 origin/main（`git show origin/main:src/data/etf/etf_fetch.py | sha256sum` 實算後寫死，測試不依賴 git）。
還原組由 difflib 逐區塊產生（每個 new 片段在現行檔恰 1 次、在基底 0 次）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

T12F_BASE_SHA = {'src/data/etf/etf_fetch.py': '7ad2760497913c1108ca8d8d9c8ad04e1bb28fc1c646b2a0c9f6d0f25a8a18a3'}

T12F_REVERT_PAIRS = {'src/data/etf/etf_fetch.py': (
('\n\n#: MIS 列必備欄位（e＝成交價、f＝預估淨值、g＝折溢價、i＝日期）。\n_MIS_ROW_REQUIRED_KEYS = (\'e\', \'f\', \'g\', \'i\')\n\n\ndef _row_complete_but_empty(row) -> bool:\n    """列「結構完整而值為空」：必備欄位鍵齊全且 e／f／g／i 皆為空字串／None／空白。\n    缺鍵＝部分回應；任一欄有值（但整體仍不可用）＝部分資料 → 皆不是（保留失敗，GPT 04:15Z）。"""\n    if not isinstance(row, dict) or any(k not in row for k in _MIS_ROW_REQUIRED_KEYS):\n        return False\n    return all(row[k] is None or str(row[k]).strip() == \'\' for k in _MIS_ROW_REQUIRED_KEYS)\n\n\ndef _tw_today_for_mis():\n    """台北今日（L0 `shared.macro_compute.tw_now`，aware UTC+8）；測試以 monkeypatch 注入。"""\n    from shared.macro_compute import tw_now as _tw_now\n    return _tw_now().date()\n\n\n#: T12-f(§1.A-3 (a)(b)):官方折溢價「暫時性抓取失敗」退避。冷卻期內同 (ticker, ver) 不重打 MIS,回同一份 None。\n_etf_official_premium_fail_cooldown = _FailCooldown()\n#: 「找不到代號」專用較長冷卻（與原快取 TTL 同量級＝TTL_15MIN）：多個不在 feed 的代號會使每檔每 180s 重打同一份\n#: 全體 all_etf.txt（NAS／來源 rate limit）；仍不快取值、不冒稱無值（AI2 工程裁 04:31Z）。\n_etf_official_premium_absent_cooldown = _FailCooldown(seconds=float(TTL_15MIN))\n\n\nclass _PremiumAbsent(_CachedFailure):\n    """本體專用：回應可解析但找不到該代號（無完整性證據）。wrapper 以較長冷卻處理；仍不入 st.cache_data。"""\n\n\ndef fetch_etf_official_premium(ticker: str, ver: int = 6) -> dict | None:\n    """抓 TWSE 官方 ETF 即時預估淨值折溢價(public wrapper,T12-f)。簽章、回傳型別不變。\n\n    **暫時性失敗**(代理＋直連皆失敗／HTTP≠200／例外／回應結構非預期)回 None,但**不進** st.cache_data\n    (原 TTL_15MIN 會把一次網路抖動凍成 15 分鐘的假「無值」),且 `FAIL_COOLDOWN_SEC` 秒內同鍵不重打上游。\n    **確定性無值**(僅：非台股代號／未設代理／有此代號的列「必備欄位鍵齊全而值皆空」且台北今日為週末)照舊快取 None；\n    「找不到代號」「平日空欄位／部分欄位／缺鍵（含週末）」因來源無回應完整性標記、亦無足夠市場狀態證據，**不**推定為確定性無值\n    （GPT c7581270667 04:15Z；未知／部分回應＝暫時性，不入快取、走冷卻）。\n    `.clear()` 同清兩者。語意見 `_fetch_etf_official_premium_body`。\n    """\n    _key = (str(ticker), str(ver))\n    _hit, _gen = _etf_official_premium_fail_cooldown.begin(_key)\n    if _hit is not _FC_NO_HIT:\n        return _hit\n    _hit_a, _gen_a = _etf_official_premium_absent_cooldown.begin(_key)\n    if _hit_a is not _FC_NO_HIT:\n        return _hit_a\n    try:\n        _res = _fetch_etf_official_premium_body(ticker, ver)\n    except _PremiumAbsent:   # 找不到代號：較長冷卻（payload 恆為 None；不引用例外變數＝A-6 流出點守衛）\n        return _etf_official_premium_absent_cooldown.fail(_key, _gen_a, None)\n    except _CachedFailure:   # 其餘暫時性失敗：payload 恆為 None\n        return _etf_official_premium_fail_cooldown.fail(_key, _gen, None)\n    _etf_official_premium_fail_cooldown.success(_key)\n    _etf_official_premium_absent_cooldown.success(_key)\n    return _res\n\n\ndef _clear_fetch_etf_official_premium() -> None:\n    getattr(_fetch_etf_official_premium_body, "clear", lambda: None)()\n    _etf_official_premium_fail_cooldown.clear()\n    _etf_official_premium_absent_cooldown.clear()\n\n\n@st.cache_data(ttl=TTL_15MIN, max_entries=100, show_spinner=False)\ndef _fetch_etf_official_premium_body(ticker: str, ver: int = 6) -> dict | None:\n    """抓 TWSE 官方「全體投信 ETF 即時預估淨值揭露」聚合 feed(繞 geo-block)。\n\n',
 '\n\n@st.cache_data(ttl=TTL_15MIN, max_entries=100, show_spinner=False)\ndef fetch_etf_official_premium(ticker: str, ver: int = 6) -> dict | None:\n    """抓 TWSE 官方「全體投信 ETF 即時預估淨值揭露」聚合 feed(繞 geo-block)。\n\n'),
("                  f'{type(_e_conn).__name__}: {scrub_secrets(str(_e_conn))}')\n    if _blocks is None:\n        print(f'[ETF 折溢價/MIS] {code}: 代理+直連皆失敗,走既有 NAV 鏈(暫時性失敗:不入快取)')\n        raise _CachedFailure(None)\n    try:\n        # v18.450 hotfix:production log 證實連線成功(HTTP 200 + json() 正常解析),\n",
 "                  f'{type(_e_conn).__name__}: {scrub_secrets(str(_e_conn))}')\n    if _blocks is None:\n        print(f'[ETF 折溢價/MIS] {code}: 代理+直連皆失敗,走既有 NAV 鏈')\n        return None\n    try:\n        # v18.450 hotfix:production log 證實連線成功(HTTP 200 + json() 正常解析),\n"),
('        if not isinstance(_blocks, list):\n            print(f\'[ETF 折溢價/MIS] {code}: all_etf.txt 回應非預期結構(非 list 也非\'\n                  f\' {{"a1": [...]}})(暫時性失敗:不入快取)\')\n            raise _CachedFailure(None)\n        _row = None\n        for _blk in _blocks:\n',
 '        if not isinstance(_blocks, list):\n            print(f\'[ETF 折溢價/MIS] {code}: all_etf.txt 回應非預期結構(非 list 也非\'\n                  f\' {{"a1": [...]}})\')\n            return None\n        _row = None\n        for _blk in _blocks:\n'),
("                break\n        if _row is None:\n            # 來源無「回應完整」標記（無總數／版本／明示該代號無資料），不得由「找不到」推定確定性無值\n            # （可能是部分／截斷回應）→ 暫時性：不入快取、走冷卻（GPT c7581270667 04:15Z）。\n            print(f'[ETF 折溢價/MIS] {code}: 投信區塊皆無此代號(無回應完整性證據:不入快取,較長冷卻)')\n            raise _PremiumAbsent(None)\n        _price = _safe_float(_row.get('e'))  # 成交價(市價)\n        _nav = _safe_float(_row.get('f'))    # 投信/總代理人預估淨值(iNAV)\n",
 "                break\n        if _row is None:\n            print(f'[ETF 折溢價/MIS] {code}: 全 24 家投信區塊皆無此代號')\n            return None\n        _price = _safe_float(_row.get('e'))  # 成交價(市價)\n        _nav = _safe_float(_row.get('f'))    # 投信/總代理人預估淨值(iNAV)\n"),
("                _out['data_date'] = _dd\n            return _out\n    except _CachedFailure:\n        raise\n    except Exception as _e:\n        print(f'[ETF 折溢價/MIS] {code}: {type(_e).__name__}: {scrub_secrets(str(_e))}')\n        raise _CachedFailure(None)   # 解析例外＝暫時性失敗:不入快取\n    # 有此代號的列但無可用值：僅在「合法市場狀態證據」下才是確定性無值——台北今日為週末（純日期，\n    # 無網路；國定假日需交易日曆，data 層不引 services ⇒ 未證＝不推定）。其餘（平日空欄位／部分欄位）\n    # 無法分辨「盤前未更新」「來源缺值」「部分回應」→ 暫時性：不入快取、走冷卻。\n    if _row_complete_but_empty(_row) and _tw_today_for_mis().weekday() >= 5:\n        print(f'[ETF 折溢價/MIS] {code}: MIS all_etf 列結構完整、值皆空(台北週末＝非交易日:確定性無值)')\n        return None\n    print(f'[ETF 折溢價/MIS] {code}: MIS all_etf 列無可用值(平日空欄位／部分欄位,無市場狀態證據:不入快取)')\n    raise _CachedFailure(None)\n\n\n",
 "                _out['data_date'] = _dd\n            return _out\n    except Exception as _e:\n        print(f'[ETF 折溢價/MIS] {code}: {type(_e).__name__}: {scrub_secrets(str(_e))}')\n    print(f'[ETF 折溢價/MIS] {code}: MIS all_etf 未回傳可用值'\n          '(非交易時段可能無即時值)')\n    return None\n\n\n"),
('\nfetch_etf_nav_history.clear = _clear_fetch_etf_nav_history\nfetch_etf_official_premium.clear = _clear_fetch_etf_official_premium\n\n\n',
 '\nfetch_etf_nav_history.clear = _clear_fetch_etf_nav_history\n\n\n'),
)}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def t12f_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回 T12-f 之前的寫法（無 pair 則原樣；只套一次）。"""
    rel = _rel(file_path)
    pairs = T12F_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code          # 已被換回
    assert all(c == 1 for c in counts), (
        f"{rel} T12-f 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_t12_revert_is_exact_base_source():
    assert set(T12F_REVERT_PAIRS) == set(T12F_BASE_SHA)
    for rel in sorted(T12F_REVERT_PAIRS):
        code = t12f_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == T12F_BASE_SHA[rel], rel


def test_t12_revert_is_idempotent():
    for rel in sorted(T12F_REVERT_PAIRS):
        once = t12f_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert t12f_revert_for(rel, once) == once, rel
