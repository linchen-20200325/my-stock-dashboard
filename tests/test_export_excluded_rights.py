"""Q21(a′)：stock.db 發布的「權利止血」＋離線層缺表 fail-loud（GPT #1199 c7582809812；AI2 核可 A/B/C）。

釘住：
- EXCLUDED_RIGHTS 涵蓋 export 會寫的 11 張表，原因僅兩種（prohibited_redistribution／rights_unverified）；
- 在名單內的表**不抓、不寫、DROP 殘表**，source_health 記 `excluded_rights`（≠ absent、≠ ok；不得被讀成已核准）；
- `export_all(excluded=None)` 逐字維持舊行為（舊測試不受影響）；`main()` 才套用 EXCLUDED_RIGHTS；
- 離線層非預期缺表 → main() 回 1（預設）／僅警告（備選旗標）；live 層缺 token 維持 warning；
- export_db.yml 的 Publish 步驟在 Export 步驟之後且 Export 無 continue-on-error（失敗即停發）。
離線、不碰網路。
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import export_stock_db as E  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
_ALL_TABLES = {n for n, _ in E._DURABLE} | {"stock_technical", "monthly_revenue", "macro_tw_signal",
                                           "futures_oi", "futures_night"}


def _boom(*_a, **_k):
    raise AssertionError("被排除的表不得被抓取／寫入")


def _patch_all_writers(monkeypatch, fn):
    monkeypatch.setattr(E, "_DURABLE", [(n, fn(n)) for n, _ in E._DURABLE])
    for name in ("write_stock_technical", "write_monthly_revenue", "write_macro_tw_signal",
                 "write_futures_oi", "write_futures_night"):
        monkeypatch.setattr(E, name, fn(name))


def _tables(db):
    c = sqlite3.connect(str(db))
    try:
        return {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        c.close()


def test_excluded_rights_covers_every_exported_table_with_known_reasons():
    assert set(E.EXCLUDED_RIGHTS) == _ALL_TABLES
    assert set(E.EXCLUDED_RIGHTS.values()) <= {E.RIGHTS_PROHIBITED, E.RIGHTS_UNVERIFIED}
    assert E.RIGHTS_PROHIBITED == "prohibited_redistribution" and E.RIGHTS_UNVERIFIED == "rights_unverified"
    # FinMind／Yahoo 衍生表＝禁止再散布（G1：現證據 0 表可留）
    # macro_tw_signal：G1 核（#1660）主源 FinMind:TaiwanBusinessIndicator → prohibited（備援 6099 另註 unverified）
    for t in ("institutional_flow", "margin", "futures_oi", "futures_night", "market_index", "macro_tw_signal"):
        assert E.EXCLUDED_RIGHTS[t] == E.RIGHTS_PROHIBITED


def test_excluded_tables_not_fetched_not_written_only_source_health(tmp_path, monkeypatch):
    _patch_all_writers(monkeypatch, lambda n: _boom)
    db = tmp_path / "s.db"
    res = E.export_all(db, token="tok", excluded=E.EXCLUDED_RIGHTS)
    assert set(res) == _ALL_TABLES and all(v == -1 for v in res.values())
    assert _tables(db) == {"source_health"}
    c = sqlite3.connect(str(db))
    st = dict(c.execute("SELECT field, status FROM source_health"))
    assert set(st) == _ALL_TABLES and set(st.values()) == {"excluded_rights"}


def test_stale_table_from_previous_db_is_dropped(tmp_path, monkeypatch):
    db = tmp_path / "s.db"
    c = sqlite3.connect(str(db)); c.execute("CREATE TABLE margin (date TEXT)"); c.commit(); c.close()
    _patch_all_writers(monkeypatch, lambda n: _boom)
    E.export_all(db, token="", excluded=E.EXCLUDED_RIGHTS)
    assert "margin" not in _tables(db)


def test_partial_exclusion_only_affects_listed_tables(tmp_path, monkeypatch):
    _patch_all_writers(monkeypatch, lambda n: (lambda *a, **k: 3))
    res = E.export_all(tmp_path / "s.db", token="t", excluded={"margin": E.RIGHTS_PROHIBITED})
    assert res["margin"] == -1 and all(v == 3 for k, v in res.items() if k != "margin")
    c = sqlite3.connect(str(tmp_path / "s.db"))
    st = dict(c.execute("SELECT field, status FROM source_health"))
    assert st["margin"] == "excluded_rights" and {v for k, v in st.items() if k != "margin"} == {"ok"}


def test_default_excluded_none_keeps_legacy_behavior(tmp_path, monkeypatch):
    calls = []
    _patch_all_writers(monkeypatch, lambda n: (lambda *a, **k: calls.append(n) or 1))
    res = E.export_all(tmp_path / "s.db", token="t")
    assert {c.removeprefix('write_') for c in calls} == _ALL_TABLES and all(v == 1 for v in res.values())


def test_health_rows_default_signature_and_distinct_statuses():
    df = E._health_rows({"a": 1, "b": -1, "c": -1}, {"a": "2026-01-01"}, {"c": E.RIGHTS_UNVERIFIED})
    assert dict(zip(df["field"], df["status"])) == {"a": "ok", "b": "absent", "c": "excluded_rights"}
    assert list(E._health_rows({"a": 1}, {})["status"]) == ["ok"]          # 舊簽章仍可用


# ── main()：套用 EXCLUDED_RIGHTS；非預期缺表 fail-loud ───────────────────────
def _run_main(monkeypatch, tmp_path, *, excluded, durable_rc, flag=True):
    monkeypatch.setattr(E, "EXCLUDED_RIGHTS", excluded)
    monkeypatch.setattr(E, "FAIL_ON_UNEXPECTED_ABSENT", flag)
    _patch_all_writers(monkeypatch, lambda n: (lambda *a, **k: durable_rc if n == "margin" else 1))
    monkeypatch.delenv("FINMIND_TOKEN", raising=False)
    return E.main(["--output", str(tmp_path / "o.db")])


def test_main_all_excluded_exits_zero_and_ships_only_source_health(monkeypatch, tmp_path):
    monkeypatch.setattr(E, "EXCLUDED_RIGHTS", dict(E.EXCLUDED_RIGHTS))
    _patch_all_writers(monkeypatch, lambda n: _boom)
    assert E.main(["--output", str(tmp_path / "o.db")]) == 0
    assert _tables(tmp_path / "o.db") == {"source_health"}


def test_main_unexpected_offline_absence_exits_nonzero(monkeypatch, tmp_path, capsys):
    rc = _run_main(monkeypatch, tmp_path, excluded={}, durable_rc=-1)
    out = capsys.readouterr().out
    assert rc == 1 and "::error::" in out and "margin" in out


def test_main_unexpected_absence_warning_only_when_flag_off(monkeypatch, tmp_path, capsys):
    rc = _run_main(monkeypatch, tmp_path, excluded={}, durable_rc=-1, flag=False)
    assert rc == 0 and "::warning::" in capsys.readouterr().out


def test_main_excluded_absence_is_expected_not_error(monkeypatch, tmp_path):
    assert _run_main(monkeypatch, tmp_path, excluded={"margin": E.RIGHTS_PROHIBITED}, durable_rc=-1) == 0


def test_main_live_layer_missing_stays_warning_not_failure(monkeypatch, tmp_path):
    _patch_all_writers(monkeypatch, lambda n: (lambda *a, **k: -1 if n == "write_futures_oi" else 1))
    monkeypatch.setattr(E, "EXCLUDED_RIGHTS", {})
    assert E.main(["--output", str(tmp_path / "o.db")]) == 0


# ── workflow：失敗即停發（不改 workflow，只釘現況）────────────────────────────
def test_workflow_publish_follows_export_and_export_not_continue_on_error():
    wf = (REPO / ".github/workflows/export_db.yml").read_text(encoding="utf-8")
    assert wf.index("python scripts/export_stock_db.py") < wf.index("git push -f origin _pub:data")
    assert "continue-on-error" not in wf


def _workflow_steps(text: str):
    """純文字解析 export job 的步驟（不依賴 PyYAML：PR Check 不裝它，importorskip 會讓守衛在 CI 恆 skip）。
    回 (job 層是否有 if、[(step 名稱, 該步驟原文)])。"""
    import re
    job = text[text.index("\n  export:"):]
    head = job.split("\n    steps:")[0]
    job_if = re.search(r"^\s{4}if:", head, re.M) is not None
    body = job.split("\n    steps:")[1]
    chunks = re.split(r"\n      - ", "\n" + body)
    steps = []
    for ch in chunks[1:]:
        m = re.search(r"name:\s*(.+)", ch)
        steps.append(((m.group(1).strip().strip('"') if m else ""), ch))
    return job_if, steps


def _publish_guard_violations(text: str):
    job_if, steps = _workflow_steps(text)
    import re
    names = [n for n, _ in steps]
    i_exp = next(i for i, n in enumerate(names) if n.startswith("Export stock.db"))
    i_pub = next(i for i, n in enumerate(names) if n.startswith("Publish stock.db"))
    bad = []
    if i_exp >= i_pub:
        bad.append("order")
    if job_if:
        bad.append("job-level if")
    for n, ch in steps[i_exp:i_pub + 1]:
        if re.search(r"^\s*if:", ch, re.M):
            bad.append(f"step if: {n}")
    return bad


def test_workflow_publish_step_has_no_if_condition():
    """Publish 步驟若帶 `if: always()`／`failure()`（或 job 層 if）會在 Export 失敗後仍發布 → 「失敗即停發」失效（D1 NIT／SF-A）。"""
    wf = (REPO / ".github/workflows/export_db.yml").read_text(encoding="utf-8")
    assert _publish_guard_violations(wf) == []


def test_mutation_step_if_always_is_caught_without_pyyaml():
    wf = (REPO / ".github/workflows/export_db.yml").read_text(encoding="utf-8")
    mut = wf.replace("      - name: Publish stock.db → data 分支\n",
                     "      - name: Publish stock.db → data 分支\n        if: always()\n", 1)
    assert mut != wf and _publish_guard_violations(mut) == ["step if: Publish stock.db → data 分支"]


def test_mutation_job_level_if_is_caught_without_pyyaml():
    wf = (REPO / ".github/workflows/export_db.yml").read_text(encoding="utf-8")
    mut = wf.replace("  export:\n    runs-on:", "  export:\n    if: always()\n    runs-on:", 1)
    assert mut != wf and "job-level if" in _publish_guard_violations(mut)


# ── D1 SF-1／SF-2 ───────────────────────────────────────────────────────────
_MARK = b"SECRET_ROW_MARKER_9f3a"


_REAL_CONNECT = sqlite3.connect


def _connect_secure_delete_off(*a, **k):
    """D1／CI：SQLite 若以 SECURE_DELETE 編譯（預設開），DROP 後頁面會被覆寫為 0 → 「只 DROP 必留位元組」的
    控制組依環境而變。這裡對每條連線顯式 `PRAGMA secure_delete=OFF`，使控制組在任何 SQLite 皆決定性成立。"""
    c = _REAL_CONNECT(*a, **k)
    c.execute("PRAGMA secure_delete=OFF")
    assert c.execute("PRAGMA secure_delete").fetchone()[0] == 0     # 前提斷言：pragma 真的是 OFF
    return c


@pytest.fixture
def secure_delete_off(monkeypatch):
    monkeypatch.setattr(sqlite3, "connect", _connect_secure_delete_off)


def _db_with_marker(path, table="margin"):
    c = sqlite3.connect(str(path))
    c.execute(f"CREATE TABLE {table} (date TEXT, v TEXT)")
    c.executemany(f"INSERT INTO {table} VALUES (?, ?)", [("2026-01-01", _MARK.decode())] * 200)
    c.commit(); c.close()


def test_excluded_table_content_not_in_published_file_bytes(tmp_path, monkeypatch, secure_delete_off):
    db = tmp_path / "s.db"
    _db_with_marker(db)
    assert _MARK in db.read_bytes()                                # 控制組：預先存在
    _patch_all_writers(monkeypatch, lambda n: _boom)
    E.export_all(db, token="", excluded=E.EXCLUDED_RIGHTS)
    assert "margin" not in _tables(db)
    assert _MARK not in db.read_bytes(), "DROP 後必須 VACUUM，否則舊資料頁仍在發布檔內"


def test_mutation_without_vacuum_leaves_bytes(tmp_path, secure_delete_off):
    """控制：只 DROP 不 VACUUM → 標記仍在檔內（證明上面的測試有鑑別力）。"""
    db = tmp_path / "s.db"
    _db_with_marker(db)
    c = sqlite3.connect(str(db)); c.execute("DROP TABLE margin"); c.commit(); c.close()
    assert _MARK in db.read_bytes()


def test_main_summary_separates_excluded_from_absent(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(E, "EXCLUDED_RIGHTS", {"margin": E.RIGHTS_PROHIBITED})
    _patch_all_writers(monkeypatch, lambda n: (lambda *a, **k: -1 if n == "write_futures_oi" else 1))
    E.main(["--output", str(tmp_path / "o.db")])
    out = capsys.readouterr().out
    assert "margin: 權利排除（prohibited_redistribution）" in out
    assert "margin: 略過(缺 token/資料)" not in out
    assert "⛔ 權利排除 1 表" in out and "（excluded_rights，≠ 缺料、≠ 已核准）" in out
    assert "1 維缺料 → futures_oi" in out and "margin" not in out.split("維缺料")[1].split("\n")[0]
