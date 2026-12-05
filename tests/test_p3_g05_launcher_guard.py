"""P3-G05-LAUNCHER-1 守衛：operable 持股版面量測工具必須是「兄弟工具」，不得動到 DEC-137 `source_hash` 範圍。

背景：`tests/ui2_viewport/measure_viewport.py` 在 `source_hash` 範圍內（`MV.source_files()`＝`src/ui2/**`＋`app_ui2.py`＋該量測腳本）。
改它（或 `app_ui2.py`／`src/ui2/**`）會使 4 份 DEC-137 證據 JSON 與 source_hash／工具 sha256 檢查全部失效。
故新增的 `holdings_operable_launcher.py`／`holdings_operable_shots.py` 與既有 `wired_status_*` 同為不在範圍內的兄弟工具。

離線可驗的做法（tests/ 不得呼叫外部 git，見 test_zz_test_portability）：
- (a) `MV.source_files()` 不含任何新檔；
- (b)(c) 4 份 DEC-137 證據 JSON 各自記錄的 `meta.source_hash` ＝ 現算的 `MV.source_hash(ROOT)`（= `src/ui2/**`、`app_ui2.py`、`measure_viewport.py` 自該證據產生以來位元組未變；
  這是動態見證，不釘死 sha，所以日後合法重產證據不需改本檔）。突變驗證：改 `measure_viewport.py` 一個字元 → 本檔 (c) 轉紅；
- (d) 新工具模組 AST 掃描：不 import 網路／取數／OAuth／`src.*`、不碰 `secrets`；
- (e) fixture 面板是合成資料（代號 9001…9099 的虛構代號）；已提交的量測 JSON 標明 fixture。
「本 PR 未改動上述檔案」的位元組級比對（對 origin/main）屬 PR 時以 git 做的人工驗證，無法在 pytest 內離線重現，不在此假裝。
結論為作者自跑，未經第二組驗證。
"""
from __future__ import annotations

import ast
import json
import pathlib
import re

import pytest

from tests.ui2_viewport import holdings_operable_launcher as LAU
from tests.ui2_viewport import holdings_operable_shots as SHOTS
from tests.ui2_viewport import measure_viewport as MV

ROOT = pathlib.Path(__file__).resolve().parents[1]
NEW_TOOLS = ("holdings_operable_launcher.py", "holdings_operable_shots.py")
TOOL_PATHS = [ROOT / "tests" / "ui2_viewport" / n for n in NEW_TOOLS]
DEC137_JSONS = [("newui2_realfeed", "viewport_measurements.json"), ("newui2_realfeed", "viewport_measurements_streamlit156.json"),
                ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven.json"),
                ("newui2_batch3b_fixture", "viewport_measurements_fixture_driven_streamlit156.json")]
OUT_DIR = ROOT / "docs" / "vnext" / "newui2_holdings_operable_viewport"
OUT_JSON = OUT_DIR / "holdings_operable_measurements.json"

#: 禁止家族：網路／取數／OAuth（模組名片段，比對小寫）；`src` 任何子模組也禁（工具只准碰 `shared.ui2_contract` 與標準函式庫、同目錄兄弟）
_BANNED_NAME_PARTS = ("requests", "proxy", "fetch", "oauth", "finmind", "yfinance", "httpx", "aiohttp", "urllib3", "gspread",
                      "googleapiclient", "google.auth", "holdings_readonly_service", "sheet_readonly", "secrets")


def _imports(path: pathlib.Path) -> list[tuple[str, int]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out: list[tuple[str, int]] = []
    for node in ast.walk(tree):       # ast.walk 含函式內的 import
        if isinstance(node, ast.Import):
            out += [(a.name, node.lineno) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            out.append((base, node.lineno))
            out += [(f"{base}.{a.name}", node.lineno) for a in node.names]
    return out


# ── (a) 新檔不在 source_hash 範圍 ───────────────────────────────────────
def test_new_tools_are_outside_source_hash_scope():
    scope = {p.relative_to(ROOT).as_posix() for p in MV.source_files(ROOT)}
    for n in NEW_TOOLS:
        assert (ROOT / "tests" / "ui2_viewport" / n).is_file()
        assert f"tests/ui2_viewport/{n}" not in scope
    non_ui2 = sorted(p for p in scope if not p.startswith("src/ui2/"))
    assert non_ui2 == ["app_ui2.py", "tests/ui2_viewport/measure_viewport.py"]      # 範圍本身未被悄悄擴大／縮小
    assert not any("holdings_operable" in p for p in scope)


def test_new_tools_are_not_collected_by_pytest():
    assert not any(n.startswith("test_") for n in NEW_TOOLS)


# ── (b)(c) DEC-137 JSON 與其來源：位元組未變的動態見證 ───────────────────
@pytest.mark.parametrize("d,name", DEC137_JSONS, ids=[f"{d}/{n}" for d, n in DEC137_JSONS])
def test_dec137_evidence_source_hash_still_matches_current_sources(d, name):
    """4 份既有證據 JSON 記錄的 source_hash 必須等於現算值：改 measure_viewport.py／app_ui2.py／src/ui2/** 任一位元組都會讓它轉紅。"""
    p = ROOT / "docs" / "vnext" / d / name
    meta = json.loads(p.read_text(encoding="utf-8"))["meta"]
    assert meta["source_hash"] == MV.source_hash(ROOT), f"{d}/{name}：來源已變動（或證據被改動），DEC-137 證據失效"


def test_measure_viewport_app_ui2_and_ui2_sources_are_part_of_the_hash():
    """確認 (c) 這把尺真的蓋到三類來源（防 source_files 被改成不含它們而讓 (c) 空轉）。"""
    scope = {p.relative_to(ROOT).as_posix() for p in MV.source_files(ROOT)}
    assert "tests/ui2_viewport/measure_viewport.py" in scope and "app_ui2.py" in scope
    assert any(p.startswith("src/ui2/") for p in scope)


# ── (d) 新工具不得 import 禁止家族 ──────────────────────────────────────
@pytest.mark.parametrize("path", TOOL_PATHS, ids=NEW_TOOLS)
def test_tools_do_not_import_network_fetch_oauth_or_src(path):
    bad = []
    for name, lineno in _imports(path):
        low = name.lower()
        if low == "src" or low.startswith("src.") or any(part in low for part in _BANNED_NAME_PARTS):
            bad.append(f"{path.name}:{lineno} import {name}")
    # tests.ui2_viewport.holdings_operable_launcher 的 'fetch' 子字串不會誤傷：名稱不含上述片段
    assert bad == []


@pytest.mark.parametrize("path", TOOL_PATHS, ids=NEW_TOOLS)
def test_tools_do_not_touch_secrets_or_network_calls(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert "secrets" not in attrs and "secrets" not in names
    assert "socket" not in names and "requests" not in names


def test_launcher_has_no_stdlib_network_module_at_all():
    """launcher 本身連 urllib／socket 都不需要（shots 只用 urllib.request 打 loopback 的 /_stcore/health，與 wired_status_shots 同）。"""
    mods = {n.split(".")[0] for n, _ in _imports(TOOL_PATHS[0])}
    assert not mods & {"urllib", "socket", "http", "ssl", "ftplib", "smtplib"}


def test_launcher_top_level_is_stdlib_only_and_has_no_import_side_effects():
    """頂層只准標準函式庫（`shared.*` 只在函式內 import），所以測試 import 本檔不會觸發 streamlit／app_ui2／任何持股服務。"""
    tree = ast.parse(TOOL_PATHS[0].read_text(encoding="utf-8"))
    top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    roots = {(a.name if isinstance(n, ast.Import) else (n.module or "")).split(".")[0] for n in top for a in getattr(n, "names", [None])}
    assert roots <= {"__future__", "os", "runpy", "sys", "types"}
    main_guard = [n for n in tree.body if isinstance(n, ast.If)]
    assert len(main_guard) == 1 and "__main__" in ast.dump(main_guard[0].test)


# ── (e) fixture 面板是合成資料 ──────────────────────────────────────────
@pytest.mark.parametrize("n", [0, 1, 3, 6, 20, LAU.MAX_ROWS])
def test_fixture_rows_are_synthetic_fictional_codes(n):
    rows = LAU.build_fixture_rows(n)
    assert len(rows) == n
    assert [r.ticker for r in rows] == [str(9001 + i) for i in range(n)]
    assert all(re.fullmatch(r"90[0-9]{2}", r.ticker) and 9001 <= int(r.ticker) <= 9099 for r in rows)
    if n >= 5:                                          # 兩條缺值路徑（⬜）都走到
        assert any(r.lots is None for r in rows) and any(r.avg_price is None for r in rows)


def test_fixture_panel_is_authorized_operable_and_deterministic():
    from shared.ui2_contract.holdings_auth import HoldingsAuthState
    p = LAU.build_fixture_panel(6)
    assert p.read.auth.state is HoldingsAuthState.AUTHORIZED and p.read.auth.reason_code is None
    assert p.operable and p.configured and p.login_url is None
    assert p.read.rows_seen == 6 and p.read.rows_dropped == 0 and p.read.read_at == LAU.FIXTURE_READ_AT
    assert LAU.build_fixture_rows(6) == LAU.build_fixture_rows(6)
    assert LAU.FIXTURE_NOTE == "合成持股，非真實資料"


def test_parse_rows_fails_loud_instead_of_silently_defaulting():
    assert LAU.parse_rows(None) == LAU.DEFAULT_ROWS and LAU.parse_rows("") == LAU.DEFAULT_ROWS and LAU.parse_rows(" 12 ") == 12
    for bad in ("abc", "-1", "100", "6.5"):
        with pytest.raises(SystemExit):
            LAU.parse_rows(bad)


def test_shots_tool_labels_evidence_as_fixture():
    assert SHOTS.EVIDENCE_KIND == MV.FIXTURE_EVIDENCE_KIND == "fixture-driven, not product evidence"
    assert set(SHOTS.VIEWPORTS.values()) == {(390, 844), (1440, 900)}


# ── 已提交的量測 JSON：必須標明 fixture（不要求通過／新鮮度） ─────────────
def test_committed_measurement_json_declares_fixture_and_synthetic_rows():
    doc = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    meta = doc["meta"]
    assert meta["fixture"] is True
    assert meta["evidence_kind"] == MV.FIXTURE_EVIDENCE_KIND
    assert "合成持股，非真實資料" in meta["note"] and meta["fixture_note"] == "合成持股，非真實資料"
    assert re.fullmatch(r"[0-9a-f]{40}", meta["git_sha"]) and re.fullmatch(r"[0-9a-f]{64}", meta["source_hash"])
    assert meta["external_requests"]["count"] == 0 and meta["external_requests"]["hosts"] == []
    for n, rows in meta["fixture_rows_detail"].items():
        assert len(rows) == int(n) and all(re.fullmatch(r"90[0-9]{2}", r["ticker"]) for r in rows)
    seen = {(r["fixture_rows"], r["viewport"]) for r in doc["results"]}
    assert seen == {(n, v) for n in meta["fixture_rows_cases"] for v in ("390x844", "1440x900")}
    assert not any(k in json.dumps(doc, ensure_ascii=False) for k in ('"pass"', '"failures"'))   # 不下通過／驗收結論
    assert all(r["page_marker"] == "p4_hold" and r["table"]["tbody_rows"] >= 0 for r in doc["results"])


def test_no_ai_attribution_or_session_urls_in_new_files():
    files = [*TOOL_PATHS, pathlib.Path(__file__), OUT_JSON, OUT_DIR / "README.md"]
    for f in files:
        txt = f.read_text(encoding="utf-8")
        for marker in ("Co-Authored" + "-By", "claude.ai" + "/code", "Generated" + " with"):
            assert marker not in txt, (f.name, marker)
