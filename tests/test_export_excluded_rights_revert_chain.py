"""test_export_excluded_rights_revert_chain.py — Q21(a′)（EXCLUDED_RIGHTS＋缺表 fail-loud）的還原鏈新頭節。

本批改動之檔被舊鏈（STATION-VIX／XV-ASOF／DEC-102／XV-EXT／XVIEW …）以「新寫法 → 舊寫法」錨點還原成基底 sha256；本批改動落在其比對範圍之內
⇒ 在各鏈頭**往前再接一節**：`asof_only_revert`、`station_vix_revert_for` 開頭先呼叫本節 `export_rights_revert_for`
（⛔ 不動任何舊表與舊基底 sha、不放寬任何斷言、不 skip、不刪測試）。有意識的接鏈，不是漏改。

基底 ＝ 本批開工前的 origin/main（可重跑：`git show <base>:<rel> | sha256sum`）。測試不依賴 git（sha 與還原組皆寫死）。
還原組於產生時驗證「套用後逐位元組等於基底」。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXPORT_RIGHTS_BASE_SHA = {'scripts/export_stock_db.py': 'd7bcaa80aa5280a4341743465cc36a4ec84d21033ff9ef7f5b8f8362aa9dbb63'}
EXPORT_RIGHTS_REVERT_PAIRS = {'scripts/export_stock_db.py': (('（`stock_health`（財報評級）為下一增量,需財報體檢管線,另接。v19.174 去識別化:原帶稱謂。）\n'
                                 '\n'
                                 '⛔ 資料權利止血（Q21(a′)，2026-12-10）：`main()` 套用 '
                                 '`EXCLUDED_RIGHTS`——名單內的表**不抓、不寫、DROP 殘表**，\n'
                                 '`source_health` 記 `excluded_rights`（≠ 已核准）；離線層非預期缺表 → 非 0 退出（停發、data '
                                 '分支保留上一版）。\n'
                                 '權利經核可後逐表自 `EXCLUDED_RIGHTS` 移除；回滾＝清空該常數。`export_all(excluded=None)` '
                                 '維持舊行為。\n'
                                 '\n',
                                 '（`stock_health`（財報評級）為下一增量,需財報體檢管線,另接。v19.174 去識別化:原帶稱謂。）\n\n'),
                                ('# ── 資料權利止血（Q21(a′)；GPT #1199 c7582809812／AI2 核可；G1 '
                                 '逐表權利結論）────────────────────────\n'
                                 '#: 權利未核定即不得公開發佈（本檔經 export_db.yml force-push 到 data 分支，屬再散布）。\n'
                                 'RIGHTS_PROHIBITED = "prohibited_redistribution"   # '
                                 '來源條款不允許再散布（Yahoo／FinMind 衍生表）\n'
                                 'RIGHTS_UNVERIFIED = "rights_unverified"           # '
                                 '自動取用／再散布權利未證實（MOPS／CBC／NDC／OGDL）\n'
                                 '#: 逐表排除名單：表 → 原因。**在名單內＝不抓、不寫、DROP 殘表、source_health 記 '
                                 '`excluded_rights`**。\n'
                                 '#: ⚠️ `excluded_rights` **不得被讀成「已核准／已核實」** —— 它只表示「權利未過關，本次不發布」。\n'
                                 '#: ⚠️ 依 G1 現證據：0 表可留（11 表皆列）。名單是**單一事實來源**：某表權利經客戶／G1 核可後，\n'
                                 '#:    只從本表移除該表（回滾＝清空本表＝單一 revert）；⛔ 不得為了「讓下游有資料」自行移除。\n'
                                 '#: 逐表原因以 G1 逐表權利結論為準（本檔不自行裁權利；填錯請 G1 更正）。\n'
                                 'EXCLUDED_RIGHTS: dict[str, str] = {\n'
                                 '    "stock_fundamentals": RIGHTS_UNVERIFIED,   # MOPS 財報快照\n'
                                 '    "market_index": RIGHTS_PROHIBITED,         # Yahoo ^TWII\n'
                                 '    "institutional_flow": RIGHTS_PROHIBITED,   # FinMind\n'
                                 '    "margin": RIGHTS_PROHIBITED,               # FinMind\n'
                                 '    "money_supply": RIGHTS_UNVERIFIED,         # CBC\n'
                                 '    "macro_tw_pmi": RIGHTS_UNVERIFIED,\n'
                                 '    "stock_technical": RIGHTS_PROHIBITED,      # FinMind／Yahoo\n'
                                 '    "monthly_revenue": RIGHTS_PROHIBITED,      # FinMind 主源\n'
                                 '    "macro_tw_signal": RIGHTS_PROHIBITED,      # 主源 '
                                 'FinMind:TaiwanBusinessIndicator（表 source 欄）；備援 data.gov.tw '
                                 '6099＝unverified（NV／近期 404）\n'
                                 '    "futures_oi": RIGHTS_PROHIBITED,           # FinMind\n'
                                 '    "futures_night": RIGHTS_PROHIBITED,        # FinMind\n'
                                 '}\n'
                                 '\n'
                                 '#: 離線層表「非預期缺失」（未列入 EXCLUDED_RIGHTS 卻被 gate 略過）時：True＝非 0 退出（Publish '
                                 '步驟不跑、data 分支保留上一版，\n'
                                 '#: 預設，AI2 裁 B）；False＝僅 `::warning::`（備選，屬本人 Gate）。\n'
                                 'FAIL_ON_UNEXPECTED_ABSENT: bool = True\n'
                                 '\n'
                                 '# ── source_health：讓「維度降級 / 缺料」看得見（下游 2026 顯示，不再默默消失） ──\n'
                                 '_HEALTH_COLS = ["field", "status", "n_rows", "as_of"]\n'
                                 '_HEALTH_OK = "ok"\n'
                                 '_HEALTH_ABSENT = "absent"        # 缺 token / 抓不到 → 該表未寫\n'
                                 '_HEALTH_EXCLUDED = "excluded_rights"   # 權利未過關 → 本次不發布（⛔ 不等於已核准）\n',
                                 '# ── source_health：讓「維度降級 / 缺料」看得見（下游 2026 顯示，不再默默消失） ──\n'
                                 '_HEALTH_COLS = ["field", "status", "n_rows", "as_of"]\n'
                                 '_HEALTH_OK = "ok"\n'
                                 '_HEALTH_ABSENT = "absent"        # 缺 token / 抓不到 → 該表未寫\n'),
                                ('    as_of_by_field: "dict[str, str | None]",\n'
                                 '    excluded: "dict[str, str] | None" = None,\n'
                                 ') -> pd.DataFrame:\n',
                                 '    as_of_by_field: "dict[str, str | None]",\n) -> pd.DataFrame:\n'),
                                ('            "status": (_HEALTH_EXCLUDED if field in (excluded or {})\n'
                                 '                       else _HEALTH_ABSENT if n < 0 else _HEALTH_OK),\n',
                                 '            "status": _HEALTH_ABSENT if n < 0 else _HEALTH_OK,\n'),
                                ('def write_source_health(conn: sqlite3.Connection, result: dict[str, int],\n'
                                 '                        excluded: "dict[str, str] | None" = None) -> '
                                 'int:\n',
                                 'def write_source_health(conn: sqlite3.Connection, result: dict[str, int]) '
                                 '-> int:\n'),
                                ('    _health_rows(result, _as_of, excluded).to_sql(\n',
                                 '    _health_rows(result, _as_of).to_sql(\n'),
                                ('def _drop_excluded(conn: sqlite3.Connection, name: str, reason: str) -> '
                                 'int:\n'
                                 '    """權利排除：不抓、不寫、DROP 殘表；回 -1（＝略過）。\n'
                                 '\n'
                                 '    ⚠️ `DROP TABLE` 只是邏輯刪除：SQLite 檔內舊資料頁仍可能殘留，**必須在 `export_all` 寫完後 '
                                 '`VACUUM`**\n'
                                 '    才會從發布檔位元組中消失（D1 SF-2；測試以檔案位元組搜尋證明）。"""\n'
                                 '    conn.execute(f\'DROP TABLE IF EXISTS "{name}"\')\n'
                                 '    _log(f"⛔ 略過 {name}：權利未過關（{reason}）—— 本次不發布（excluded_rights ≠ 已核准）")\n'
                                 '    return -1\n'
                                 '\n'
                                 '\n'
                                 'def export_all(db_path: Path, token: str, stock_ids: list[str] | None = '
                                 'None,\n'
                                 '               excluded: "dict[str, str] | None" = None) -> dict[str, '
                                 'int]:\n'
                                 '    """`excluded`：{表: 原因}；在內的表**不抓、不寫**（`main()` 傳 `EXCLUDED_RIGHTS`）。\n'
                                 '    預設 None＝不排除（舊呼叫端／測試行為逐字不變）。"""\n'
                                 '    ex = excluded or {}\n'
                                 '    db_path.parent.mkdir(parents=True, exist_ok=True)\n'
                                 '    conn = sqlite3.connect(str(db_path))\n'
                                 '    result: dict[str, int] = {}\n'
                                 '    try:\n'
                                 '        for name, fn in _DURABLE:                 # 離線層：任一失敗即 '
                                 'raise（Fail-Loud）\n'
                                 '            result[name] = _drop_excluded(conn, name, ex[name]) if name in '
                                 'ex else fn(conn)\n'
                                 '        live = (\n'
                                 '            ("stock_technical", lambda: write_stock_technical(\n'
                                 '                conn, stock_ids or _DEFAULT_STOCK_IDS, token)),\n'
                                 '            ("monthly_revenue", lambda: write_monthly_revenue(conn, '
                                 'token)),\n'
                                 '            ("macro_tw_signal", lambda: write_macro_tw_signal(conn, '
                                 'token)),\n'
                                 '            ("futures_oi", lambda: write_futures_oi(conn, token)),\n'
                                 '            ("futures_night", lambda: write_futures_night(conn, token)),\n'
                                 '        )\n'
                                 '        for name, fn in live:\n'
                                 '            result[name] = _drop_excluded(conn, name, ex[name]) if name in '
                                 'ex else fn()\n'
                                 '        write_source_health(conn, result, ex)\n'
                                 '        conn.commit()\n'
                                 '        conn.execute("VACUUM")     # DROP 後釋放資料頁：被排除／DROP '
                                 '的表內容不得殘留在發布檔位元組裡（SF-2）\n',
                                 'def export_all(db_path: Path, token: str, stock_ids: list[str] | None = '
                                 'None) -> dict[str, int]:\n'
                                 '    db_path.parent.mkdir(parents=True, exist_ok=True)\n'
                                 '    conn = sqlite3.connect(str(db_path))\n'
                                 '    result: dict[str, int] = {}\n'
                                 '    try:\n'
                                 '        for name, fn in _DURABLE:                 # 離線層：任一失敗即 '
                                 'raise（Fail-Loud）\n'
                                 '            result[name] = fn(conn)\n'
                                 '        result["stock_technical"] = write_stock_technical(\n'
                                 '            conn, stock_ids or _DEFAULT_STOCK_IDS, token\n'
                                 '        )\n'
                                 '        result["monthly_revenue"] = write_monthly_revenue(conn, token)\n'
                                 '        result["macro_tw_signal"] = write_macro_tw_signal(conn, token)\n'
                                 '        result["futures_oi"] = write_futures_oi(conn, token)\n'
                                 '        result["futures_night"] = write_futures_night(conn, token)\n'
                                 '        write_source_health(conn, result)\n'
                                 '        conn.commit()\n'),
                                ('    result = export_all(out, token, ids or None, '
                                 'excluded=EXCLUDED_RIGHTS)\n'
                                 '\n'
                                 '    print(f"✅ stock.db 已更新 → {out}")\n'
                                 '    for name, n in result.items():\n'
                                 '        if name in EXCLUDED_RIGHTS:\n'
                                 '            print(f"   {name}: 權利排除（{EXCLUDED_RIGHTS[name]}）")\n'
                                 '        else:\n'
                                 '            print(f"   {name}: {\'略過(缺 token/資料)\' if n < 0 else f\'{n} '
                                 '列\'}")\n'
                                 '    absent = [name for name, n in result.items() if n < 0 and name not in '
                                 'EXCLUDED_RIGHTS]\n'
                                 '    if absent:\n'
                                 '        print(f"🩺 source_health：{len(absent)} 維缺料 → {\', '
                                 '\'.join(absent)}（下游 2026 會標降級）")\n'
                                 '    _excl = [name for name in result if name in EXCLUDED_RIGHTS]\n'
                                 '    if _excl:\n'
                                 '        print(f"⛔ 權利排除 {len(_excl)} 表（excluded_rights，≠ 缺料、≠ 已核准）："\n'
                                 '              + "、".join(f"{n}（{EXCLUDED_RIGHTS[n]}）" for n in _excl))\n'
                                 '    # Q21(a′) 缺表 fail-loud：**離線層**表「非預期」缺失（未列入 EXCLUDED_RIGHTS 卻被 gate '
                                 '略過／DROP）→ 非 0 退出。\n'
                                 '    #   export_db.yml 的 Publish 步驟接在本步驟之後，本步驟失敗即不發布 → data '
                                 '分支保留上一版（不沿用缺表／過期表）。\n'
                                 '    #   live 層缺 token／抓不到＝文件化的設計（見檔頭 Fail-Loud 說明），維持 warning 不退出。\n'
                                 '    _unexpected = [n for n, _fn in _DURABLE if result.get(n, 0) < 0 and n '
                                 'not in EXCLUDED_RIGHTS]\n'
                                 '    if _unexpected:\n'
                                 '        if FAIL_ON_UNEXPECTED_ABSENT:\n'
                                 '            print(f"::error::stock.db 離線層非預期缺表：{\', \'.join(_unexpected)} '
                                 '—— 停止發布（data 分支保留上一版）")\n'
                                 '            return 1\n'
                                 '        print(f"::warning::stock.db 離線層非預期缺表：{\', '
                                 '\'.join(_unexpected)}（僅警告，仍發布）")\n',
                                 '    result = export_all(out, token, ids or None)\n'
                                 '\n'
                                 '    print(f"✅ stock.db 已更新 → {out}")\n'
                                 '    for name, n in result.items():\n'
                                 '        print(f"   {name}: {\'略過(缺 token/資料)\' if n < 0 else f\'{n} '
                                 '列\'}")\n'
                                 '    absent = [name for name, n in result.items() if n < 0]\n'
                                 '    if absent:\n'
                                 '        print(f"🩺 source_health：{len(absent)} 維缺料 → {\', '
                                 '\'.join(absent)}（下游 2026 會標降級）")\n'))}


def export_rights_revert_for(file_path, code: str) -> str:
    """換回本批之前的寫法（非本批的檔或已換回則原樣；只套一次）。"""
    p = Path(file_path)
    rel = (p.resolve().relative_to(REPO) if p.is_absolute() else p).as_posix()
    pairs = EXPORT_RIGHTS_REVERT_PAIRS.get(rel)
    if not pairs:
        return code
    counts = [code.count(new) for new, _old in pairs]
    if all(c == 0 for c in counts):
        return code
    assert all(c == 1 for c in counts), f"{rel} EXPORT_RIGHTS 還原組錨點漂移 {counts}"
    for new, old in pairs:
        code = code.replace(new, old)
    return code


def test_export_rights_revert_is_exact_base_source():
    assert set(EXPORT_RIGHTS_REVERT_PAIRS) == set(EXPORT_RIGHTS_BASE_SHA)
    for rel in sorted(EXPORT_RIGHTS_REVERT_PAIRS):
        code = export_rights_revert_for(rel, (REPO / rel).read_text(encoding="utf-8"))
        assert hashlib.sha256(code.encode("utf-8")).hexdigest() == EXPORT_RIGHTS_BASE_SHA[rel], rel
        assert export_rights_revert_for(rel, code) == code, rel


def test_export_rights_anchors_present_once_and_never_in_base():
    for rel, pairs in EXPORT_RIGHTS_REVERT_PAIRS.items():
        cur = (REPO / rel).read_text(encoding="utf-8")
        base = export_rights_revert_for(rel, cur)
        for new, old in pairs:
            assert cur.count(new) == 1 and base.count(new) == 0 and base.count(old) == 1, rel


def test_export_rights_revert_ignores_other_files():
    assert export_rights_revert_for("src/services/other.py", "x") == "x"


def test_chain_head_calls_export_rights_first():
    """`export_taipei_revert_for`（本檔的既有鏈頭，Z40／Taipei 鏈由此進入）必須先呼叫本節。"""
    import inspect

    from tests.test_export_taipei_today_revert_chain import export_taipei_revert_for
    src = inspect.getsource(export_taipei_revert_for)
    assert "export_rights_revert_for" in src
    assert src.index("export_rights_revert_for") < src.index("EXPORT_TAIPEI_REVERT_PAIRS")
