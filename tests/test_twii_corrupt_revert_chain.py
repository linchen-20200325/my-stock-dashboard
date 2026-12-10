"""tests/test_twii_corrupt_revert_chain.py — W-TWII-CORRUPT-A（DG-TWII-CORRUPT-STATE 方案 A，客戶裁示 #1199 c7527759854）的還原鏈新頭節。

═══ 為什麼需要 ════════════════════════════════════════════════
本批在 `src/data/macro/macro_cache_reader.py` 新增 `READ_STATUS_*`／`_read_parquet_with_status`／`_mark_read_status`，
並讓 `load_twii_close`／`load_twii_ohlc` 在**空結果**上掛 `.attrs["read_status"]`；`src/services/market_twii_view_service.py`
新增 `_corrupt_read_reason`＋獨立欄位 `read_corrupt`（`failed` 語意不變）；`real_feed.py`／`real_canonical.py` 讓 UI2 讀它走紅。這四檔被舊鏈（TWII-OHLC／B2／D2／Z40／Z63／C1／P4…）以
「新寫法 → 舊寫法」錨點還原成各自基底 sha256；本批改動落在它們的比對範圍之內 ⇒ 在鏈頭**往前再接一節**：
`mm_revert_for` 開頭先呼叫本節 `twii_corrupt_revert_for`（比照 MM 對 S4 的作法；⛔ 不動任何舊表與舊基底 sha、
不放寬任何斷言、不 skip）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main `9e45783b`。可重跑驗證（每檔 sha 皆應等於下表 `TWII_CORRUPT_BASE_SHA`）：

    for f in src/data/macro/macro_cache_reader.py src/services/market_twii_view_service.py src/services/ui2/real_feed.py src/services/ui2/real_canonical.py; do echo "$f $(git show 9e45783b:$f | sha256sum | cut -d' ' -f1)"; done

測試不依賴 git（sha 與還原組皆寫死）。還原組由 difflib 逐區塊自動產生（含必要上下文；每個 new 片段在現行檔恰 1 次、
在基底 0 次），並於產生時驗證「依序套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

TWII_CORRUPT_BASE_SHA = {'src/data/macro/macro_cache_reader.py': '0a7fe6d3be1830694cb98850c1626c12cf0c9c4f832aca575f610f0ccc03126e',
 'src/services/market_twii_view_service.py': 'c59d64c7f63d871e7b8157fef9fae745856b6830217f0a136c1b930ca9add1b4',
 'src/services/ui2/real_canonical.py': '89b55dcbf87eac8d7972953e8419115f4fbfc188ae32eb2d05f31a02a1dbb3b1',
 'src/services/ui2/real_feed.py': '90fcec0ef4afe0a278aa42560bbc5f743055bac64cdc1f16bb477d87c21a7201'}

TWII_CORRUPT_REVERT_PAIRS = {'src/data/macro/macro_cache_reader.py': (('import functools\n', ''),
                                          ('#: 方案 A（DG-TWII-CORRUPT-STATE，客戶裁示 #1199 c7527759854）：TWII '
                                           '讀檔「空結果」的原因碼。\n'
                                           '#: 只由 `load_twii_close` / `load_twii_ohlc` 在**回空**時掛在 '
                                           '`.attrs["read_status"]`（`read_detail` 為說明字串）；\n'
                                           '#: 讀成功時不掛（既有 `.attrs` 完全不變）。⛔ `load_parquet_safe` 本體與其他呼叫點不變。\n'
                                           'READ_STATUS_MISSING_FILE = "missing_file"          # 缺檔 → '
                                           '灰（資料未取得）\n'
                                           'READ_STATUS_EMPTY = "empty"                        # 合法空表（0 列）→ '
                                           '灰（資料未取得）\n'
                                           'READ_STATUS_CORRUPT = "corrupt"                    # '
                                           '壞檔／截斷／無法解讀（parquet 讀取丟例外）→ 紅\n'
                                           'READ_STATUS_MISSING_COLUMNS = "missing_columns"    # 必要欄位缺失 → 紅\n'
                                           'READ_STATUS_MALFORMED = "malformed"                # '
                                           '讀得到但結構／轉型錯誤（如 close 非數值）→ 紅\n'
                                           '#: 應走紅色（系統真錯誤）的原因碼；其餘（缺檔／合法空表）走灰。L3 以此判定，不自行重讀檔。\n'
                                           'READ_STATUS_RED: frozenset = frozenset(\n'
                                           '    {READ_STATUS_CORRUPT, READ_STATUS_MISSING_COLUMNS, '
                                           'READ_STATUS_MALFORMED})\n'
                                           '\n'
                                           '\n'
                                           'def _read_parquet_with_status(path: Path, required_cols: set, *, '
                                           'quiet: bool = False) -> tuple:\n'
                                           '    """與 `load_parquet_safe` 同樣的「讀不到→None」，但判定順序為缺欄先於空表（見下），回 '
                                           '`(df|None, read_status, detail)`（僅 TWII 兩個 loader 使用）。\n'
                                           '    `quiet=True`：不印 log（呼叫端已印過；避免同一次失敗重複出聲）。"""\n'
                                           '    if not path.exists():\n'
                                           '        return None, READ_STATUS_MISSING_FILE, ""\n'
                                           '    try:\n'
                                           '        df = pd.read_parquet(path)\n'
                                           '    except Exception as e:  # noqa: BLE001\n'
                                           '        if not quiet:\n'
                                           '            print(f"[macro_cache_reader/load_parquet_safe] '
                                           '{path.name} 讀檔失敗:{e}")\n'
                                           '        return None, READ_STATUS_CORRUPT, f"{type(e).__name__}: '
                                           '{e}"\n'
                                           '    # 先判缺欄、再判 0 列：「0 列且缺必要欄位」不是合法空表（schema 不符 → 紅）；0 '
                                           '列但欄位齊全才是合法空表（灰）。\n'
                                           '    _missing = sorted(set(required_cols) - set(df.columns))\n'
                                           '    if _missing:\n'
                                           '        if not quiet:\n'
                                           '            print(f"[macro_cache_reader/load_parquet_safe] '
                                           '{path.name} 缺必要欄位:{_missing}")\n'
                                           '        return None, READ_STATUS_MISSING_COLUMNS, f"缺必要欄位 '
                                           '{_missing}"\n'
                                           '    if df.empty:\n'
                                           '        return None, READ_STATUS_EMPTY, ""\n'
                                           '    return df, "", ""\n'
                                           '\n'
                                           '\n'
                                           'def _mark_read_status(empty_obj, status: str, detail: str):\n'
                                           '    """在**空結果**上掛 `read_status`／`read_detail`（schema-additive；極舊 '
                                           'pandas 無 `.attrs` 時不影響資料）。"""\n'
                                           '    try:\n'
                                           '        empty_obj.attrs["read_status"] = status\n'
                                           '        empty_obj.attrs["read_detail"] = detail\n'
                                           '    except Exception:  # noqa: BLE001\n'
                                           '        pass\n'
                                           '    return empty_obj\n'
                                           '\n'
                                           '\n',
                                           ''),
                                          ('    df, _rs, _rd = _read_parquet_with_status(path, {"date", '
                                           '"close"})\n',
                                           '    df = load_parquet_safe(path, {"date", "close"})\n'),
                                          ('        return _mark_read_status(pd.Series(dtype=float, '
                                           'name="twii_close"), _rs, _rd)\n',
                                           '        return pd.Series(dtype=float, name="twii_close")\n'),
                                          ('        return _mark_read_status(pd.Series(dtype=float, '
                                           'name="twii_close"),\n'
                                           '                                 READ_STATUS_MALFORMED, '
                                           'f"{type(e).__name__}: {e}")\n',
                                           '        return pd.Series(dtype=float, name="twii_close")\n'),
                                          ('\n'
                                           '\n'
                                           '# 方案 A：`load_twii_ohlc` **本體一字不動**（#1099 PR-1 還原鏈錨點涵蓋整個函式）；空結果的 '
                                           '`read_status` 由此薄包裝補上。\n'
                                           '# 只在回空時才重判原因（`quiet=True` 不重複印 log）；讀成功的路徑零額外 I/O、`.attrs` 不變。\n'
                                           '# 回空且檔案可讀、非空、欄位齊全 ⇒ 只可能是本體 try 內的轉型失敗 ⇒ '
                                           '`READ_STATUS_MALFORMED`（本體不 dropna，無「全 NaN」空結果）。\n'
                                           '_load_twii_ohlc_body = load_twii_ohlc\n'
                                           '\n'
                                           '\n'
                                           '@functools.wraps(_load_twii_ohlc_body)\n'
                                           'def load_twii_ohlc(\n'
                                           '    cache_dir: Path = DEFAULT_PARQUET_CACHE_DIR,\n'
                                           '    *,\n'
                                           '    today=None,\n'
                                           ') -> pd.DataFrame:\n'
                                           '    out = _load_twii_ohlc_body(cache_dir, today=today)\n'
                                           '    if len(out) == 0:\n'
                                           '        _df, _rs, _rd = _read_parquet_with_status(\n'
                                           '            cache_dir / "twii_ohlcv.parquet", {"date", '
                                           '*TWII_OHLC_COLUMNS}, quiet=True)\n'
                                           '        if _df is None:\n'
                                           '            _mark_read_status(out, _rs, _rd)\n'
                                           '        else:\n'
                                           '            _mark_read_status(out, READ_STATUS_MALFORMED, "日 K '
                                           '欄位轉型失敗（檔案可讀、欄位齊全）")\n'
                                           '    return out\n',
                                           '')),
 'src/services/market_twii_view_service.py': (('            （「讀不到」，L5 標灰）。v3 §02 灰紅分離。**語意不變**（舊 UI 等既有 '
                                               'consumer 依此）。\n'
                                               '        read_corrupt／read_corrupt_error: W-TWII-CORRUPT-A（方案 '
                                               'A，DEC-241）新增的**獨立**欄位：L1 空結果的 `read_status`\n'
                                               '            屬壞檔類（壞檔／截斷／必要欄位缺失／結構轉型錯誤）→ True；只有 UI2 TWII 卡與日 '
                                               'K 的紅色路徑讀它，`failed`／`error` 不動。\n',
                                               '            （「讀不到」，L5 標灰）。v3 §02 灰紅分離。\n'),
                                              ('    # ── W-TWII-CORRUPT-A（DEC-241）：壞檔類讀取（獨立欄位；⛔ 不動 `failed` '
                                               '的語意——舊 UI 等既有 consumer 仍把它當灰態）──\n'
                                               '    #: True ＝ L1 `read_status` 屬壞檔類（壞檔／截斷／必要欄位缺失／結構轉型錯誤）；只有 '
                                               'UI2 TWII 卡與日 K 的紅色路徑讀它。\n'
                                               '    read_corrupt: bool = False\n'
                                               '    #: 壞檔類的說明（`ParquetCorrupt: {read_status}: {detail}`）；⛔ '
                                               '不外露到使用者畫面（UI2 只取型別名＋固定句），只進 log。\n'
                                               '    read_corrupt_error: str = ""\n',
                                               ''),
                                              ('        _bad_read = _corrupt_read_reason(_s)\n'
                                               '        if _bad_read:\n'
                                               '            # 方案 A（DG-TWII-CORRUPT-STATE）：壞檔／截斷／必要欄位缺失／結構錯誤 '
                                               '＝ 系統真錯誤 → `read_corrupt`（UI2 紅，既有固定文案）；\n'
                                               '            # 缺檔／合法空表（無紅色原因碼）維持下一行的灰「資料未取得」。\n'
                                               '            # `failed` 維持 False、`error` 維持既有灰態說明：舊 UI（圖 A '
                                               '等）行為不變；UI2 讀 `read_corrupt` 走紅。\n'
                                               '            return TwiiTrendView(ok=False, '
                                               'error=_UNREADABLE_TEXT, read_corrupt=True, '
                                               'read_corrupt_error=_bad_read)\n',
                                               ''),
                                              ('\n'
                                               '\n'
                                               'def _corrupt_read_reason(_obj) -> str:\n'
                                               '    """方案 A：L1 空結果的 `.attrs["read_status"]` '
                                               '屬壞檔類（`READ_STATUS_RED`）→ 回 `ParquetCorrupt: …`（供 '
                                               '`failed=True`），\n'
                                               '    否則（缺檔／合法空表／沒有 read_status）回 `""`。⛔ 不重讀檔、不補值；error '
                                               '字串的型別前綴沿用 `Type: msg` 慣例。"""\n'
                                               '    try:\n'
                                               '        from src.data.macro.macro_cache_reader import '
                                               'READ_STATUS_RED\n'
                                               '        _a = getattr(_obj, "attrs", None) or {}\n'
                                               '        _st = _a.get("read_status")\n'
                                               '        if _st in READ_STATUS_RED:\n'
                                               '            return f"ParquetCorrupt: {_st}: '
                                               '{_a.get(\'read_detail\') or \'—\'}"\n'
                                               '    except Exception as _e:  # noqa: BLE001 — '
                                               '判定本身出錯不得改變既有灰態（保守維持原行為），但要講出來（§1）\n'
                                               '        print(f"[market_twii_view_service] '
                                               '讀取原因碼判定失敗（維持灰態）：{_e!r}")\n'
                                               '        return ""\n'
                                               '    return ""\n',
                                               ''),
                                              ('            _bad_read = _corrupt_read_reason(_df)\n'
                                               '            if _bad_read:\n'
                                               '                # 方案 A：壞檔類 → `read_corrupt`（UI2 紅；日 K '
                                               '一律不畫；ohlc_error 同既有讀取失敗碼）；`failed` 不動。\n'
                                               '                return TwiiTrendView(ok=False, '
                                               'error=_UNREADABLE_TEXT, read_corrupt=True, '
                                               'read_corrupt_error=_bad_read,\n'
                                               '                                     ohlc_requested=True, '
                                               'ohlc_ok=False, ohlc_error=READ_FAILED, '
                                               'ohlc_detail=_bad_read)\n',
                                               '')),
 'src/services/ui2/real_canonical.py': (('            ok=bool(v.ok), failed=bool(v.failed or '
                                         'v.read_corrupt), error_type=error_type, ohlc_ok=v.ohlc_ok,\n',
                                         '            ok=bool(v.ok), failed=bool(v.failed), '
                                         'error_type=error_type, ohlc_ok=v.ohlc_ok,\n'),),
 'src/services/ui2/real_feed.py': (('def _red_error_type(v) -> str:\n'
                                    '    """紅色事實的例外型別名：L3 `failed`（讀取例外）→ 取 `error` '
                                    '的型別；W-TWII-CORRUPT-A（DEC-241）`read_corrupt`\n'
                                    '    （壞檔類）→ 取 `read_corrupt_error` 的型別（`ParquetCorrupt`）；其餘（灰／正常）→ '
                                    '""。只取型別名，說明文字不外露。"""\n'
                                    '    if v.failed:\n'
                                    '        return _type_of_service_error(v.error)\n'
                                    '    if v.read_corrupt:\n'
                                    '        return _type_of_service_error(v.read_corrupt_error)\n'
                                    '    return ""\n'
                                    '\n'
                                    '\n',
                                    ''),
                                   ('        if v.read_corrupt:\n'
                                    '            print(f"[ui2.real_feed] 台股快取壞檔類（只進 '
                                    'log）：{v.read_corrupt_error}")\n',
                                    ''),
                                   ('            error_type=_red_error_type(v),\n'
                                    '            failed=bool(v.failed or v.read_corrupt), '
                                    'source=str(v.source), upstream_state=v.upstream_state,\n',
                                    '            error_type=_type_of_service_error(v.error) if v.failed else '
                                    '"",\n'
                                    '            failed=bool(v.failed), source=str(v.source), '
                                    'upstream_state=v.upstream_state,\n'),
                                   ('        fact = twii_kbar_fact_of(v, error_type=_red_error_type(v), '
                                    'days=days)\n',
                                    '        fact = twii_kbar_fact_of(v, '
                                    'error_type=_type_of_service_error(v.error) if v.failed else "", '
                                    'days=days)\n'))}


def _rel(file_path) -> str:
    p = Path(file_path)
    return (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()


def twii_corrupt_revert_for(file_path, code: str) -> str:
    """給模組 `__file__`（或 repo 相對路徑）與原始碼，換回 W-TWII-CORRUPT-A 之前的寫法（無 pair 則原樣；只套一次）。"""
    # 📌 A-6（有意識的接鏈，⛔ 不是漏改）：取數層例外輸出 scrub 的最新一批先換回；⛔ 不動本表還原組與基底 sha。
    from tests.test_a6_revert_chain import a6_revert_for
    code = a6_revert_for(file_path, code)
    rel = _rel(file_path)
    pairs = TWII_CORRUPT_REVERT_PAIRS.get(rel, ())
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code          # 已被前一個掛點換回
    assert all(c == 1 for c in counts), (
        f"{rel} W-TWII-CORRUPT-A 還原組錨點漂移（各組出現次數 {counts}；應全 1 或全 0）—— 須重產還原組")
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_twii_corrupt_revert_is_exact_base_source():
    assert set(TWII_CORRUPT_REVERT_PAIRS) == set(TWII_CORRUPT_BASE_SHA)
    for rel in sorted(TWII_CORRUPT_REVERT_PAIRS):
        code = twii_corrupt_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == TWII_CORRUPT_BASE_SHA[rel], rel


def test_twii_corrupt_revert_is_idempotent():
    for rel in sorted(TWII_CORRUPT_REVERT_PAIRS):
        once = twii_corrupt_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert twii_corrupt_revert_for(rel, once) == once, rel


def test_twii_corrupt_anchors_present_once_in_current_file_and_never_in_base():
    """每個新片段在現行檔恰 1 次；還原後 0 次 —— 防止還原組變成空轉。"""
    for rel, pairs in TWII_CORRUPT_REVERT_PAIRS.items():
        # 📌 A-6 接鏈：錨點成立於「A-6 之前」的現檔狀態（A-6 只在例外輸出外包 scrub_secrets；仍須恰 1 次，不放寬）
        from tests.test_a6_revert_chain import a6_revert_for
        cur_raw = (REPO / rel).read_text(encoding="utf-8")
        cur = a6_revert_for(rel, cur_raw)
        base = twii_corrupt_revert_for(rel, cur)
        for new, _old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0, (rel, new[:60])
            assert cur_raw.count(new) <= 1, (rel, new[:60])   # 現檔（含 A-6 scrub）絕不重複；錨點若落在 A-6 改寫的行內則現檔為 0（由 test_a6_revert_chain 鎖定該行的 scrub 還原）


def test_twii_corrupt_revert_removes_every_read_status_marker():
    """自證：還原後的基底碼不含任何本批識別字。"""
    for rel in TWII_CORRUPT_REVERT_PAIRS:
        base = twii_corrupt_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        for marker in ("READ_STATUS_", "_read_parquet_with_status", "_mark_read_status", "_corrupt_read_reason"):
            assert marker not in base, (rel, marker)


def test_mm_head_calls_this_node_first():
    """原鏈頭 `mm_revert_for` 必須先呼叫本節（否則舊批次的基底 sha 守衛看到的是本批的新寫法）。"""
    import inspect

    from tests.test_w_mm_revert_chain import MM_REVERT_PAIRS, mm_revert_for
    src = inspect.getsource(mm_revert_for)
    assert src.index("twii_corrupt_revert_for(rel, code)") < src.index("MM_REVERT_PAIRS.get(rel")
    del MM_REVERT_PAIRS
