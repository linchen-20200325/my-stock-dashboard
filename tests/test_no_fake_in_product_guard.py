"""No-Fake 守衛（客戶 R23.177 硬規則）：**產品碼不得含任何可達的 FAKE 資料路徑**。

規則（客戶原文意旨）：FAKE 不是真功能；沒有有效真資料時一律顯示標準空態，不得顯示示意資料。測試夾具只能在測試中載入。

本檔守四件事，且每一件都有「拔掉修復／注入違規就必須轉紅」的 teeth（鏡像 CLAUDE.md §03-1 突變測試）：

(1) 產品碼不 import `tests.*`／任何 fixtures（靜態 AST，掃 `src/**`、`shared/**`、`app.py`、`app_ui2.py`；另以子行程驗證匯入 UI2 殼後 `sys.modules` 無 tests）。
(2) `src/ui2/**` 與 `app_ui2.py` 不含 FAKE 軸／開發面的識別字（`scenarios`／`preview_feed`／`ui2_dev`／`ui2_scenario`／`ui2_account`／
    `ui2_feed`／`FEED_FAKE`／`get_preview_page_vm`／夾具 launcher 的 `fx_*` query）；唯一白名單＝`src/ui2/shell/css.py` 的 `ui2_dev` 恰 2 處
    （死 CSS 選擇器＋註解；`tests/fixtures/ui2_lookup_p1_flag_off_golden.json` 內嵌整份 CSS 字串，改它＝改 golden，本批不動；有理由、有上限）。
(3) 行為：殘留的 session 值（`ui2_feed=fake`／`ui2_scenario`／`ui2_account`／`ui2_dev`）與 `?ui2_dev=1` 等 query，產品逐元素等同乾淨 Real
    （fail closed）；一般入口沒有任何 selectbox／開發面；五頁都只有 Real 標示。
(4) 突變：把「殘留值會被採信」（fail-open）接回去，(3) 的判定必須轉紅。
"""
from __future__ import annotations

import ast
import pathlib
import re
import subprocess
import sys

import pytest

from shared.ui2_contract.pages import PAGE_IDS
from shared.ui2_contract.text import PREVIEW_BANNER_TEXT, REAL_PREVIEW_BANNER_TEXT

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_UI2 = ROOT / "app_ui2.py"

# ── (1) 產品碼不得載入測試碼 ─────────────────────────────────────────────
PRODUCT_GLOBS = ("src/**/*.py", "shared/**/*.py", "app.py", "app_ui2.py")


def _product_files(root: pathlib.Path) -> list[pathlib.Path]:
    out: list[pathlib.Path] = []
    for g in PRODUCT_GLOBS:
        out += [p for p in root.glob(g) if "__pycache__" not in p.parts]
    return sorted(set(out))


def find_test_imports(source: str) -> list[str]:
    bad: list[str] = []
    for n in ast.walk(ast.parse(source)):
        mods: list[str] = []
        if isinstance(n, ast.ImportFrom) and n.module:
            mods = [n.module] + [f"{n.module}.{a.name}" for a in n.names]
        elif isinstance(n, ast.Import):
            mods = [a.name for a in n.names]
        for m in mods:
            if m == "tests" or m.startswith("tests.") or ".fixtures" in m or m.startswith("fixtures"):
                bad.append(m)
    return bad


def scan_product_imports(root: pathlib.Path) -> list[str]:
    out = []
    for f in _product_files(root):
        for m in find_test_imports(f.read_text(encoding="utf-8")):
            out.append(f"{f.relative_to(root).as_posix()}: import {m}")
    return out


def test_product_never_imports_tests_or_fixtures():
    files = _product_files(ROOT)
    assert len(files) > 100 and any(f.name == "app_ui2.py" for f in files)       # 守衛有東西可掃（不空轉）
    assert scan_product_imports(ROOT) == []


@pytest.mark.parametrize("line", [
    "from tests.fixtures.ui2.inject import use_fake",
    "import tests.fixtures.ui2.inject",
    "from tests.fixtures.ui2 import inject",
    "from tests import fixtures",
    "import fixtures.ui2",
])
def test_import_guard_has_teeth(line):
    assert find_test_imports(line + "\n") != []
    assert find_test_imports("from src.ui2.shell import app\nimport streamlit as st\n") == []


def test_import_guard_has_teeth_on_a_real_product_file(tmp_path):
    for rel in ("src/ui2/shell/app.py", "app_ui2.py", "src/services/ui2/real_canonical.py", "shared/ui2_contract/pages.py"):
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text((ROOT / rel).read_text(encoding="utf-8") + "\nfrom tests.fixtures.ui2.inject import use_fake\n", encoding="utf-8")
    got = scan_product_imports(tmp_path)
    assert {g.split(":")[0] for g in got} == {"src/ui2/shell/app.py", "app_ui2.py", "src/services/ui2/real_canonical.py",
                                              "shared/ui2_contract/pages.py"}, got
    assert all("tests.fixtures.ui2.inject" in g for g in got), got


_RUNTIME_PROBE = """
import sys
sys.path.insert(0, {root!r})
{extra}
import src.ui2.shell.app, src.ui2.views.market, src.ui2.views.target, src.ui2.views.hold, src.ui2.views.me, src.ui2.views.data
import src.ui2.components.html
print("\\n".join(sorted(m for m in sys.modules if m == "tests" or m.startswith("tests."))))
"""


def _loaded_test_modules(extra: str = "") -> list[str]:
    r = subprocess.run([sys.executable, "-c", _RUNTIME_PROBE.format(root=str(ROOT), extra=extra)],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    return [x for x in r.stdout.splitlines() if x]


def test_ui2_product_runtime_loads_no_test_module():
    assert _loaded_test_modules() == []


def test_runtime_probe_has_teeth_when_a_test_module_is_loaded():
    assert "tests.fixtures.ui2" in " ".join(_loaded_test_modules("import tests.fixtures.ui2"))


# ── (2) 識別字守衛 ─────────────────────────────────────────────────────
FORBIDDEN_TOKENS = ("scenarios", "preview_feed", "ui2_dev", "ui2_scenario", "ui2_account", "ui2_feed", "FEED_FAKE",
                    "get_preview_page_vm", "fx_scenario", "fx_account")
#: 白名單：(相對路徑, token) → 允許的**上限**次數。只此一條，且附理由（見模組 docstring (2)）。
TOKEN_ALLOWLIST = {("src/ui2/shell/css.py", "ui2_dev"): 2}


def _ui2_product_files(root: pathlib.Path) -> list[pathlib.Path]:
    files = [p for p in (root / "src" / "ui2").rglob("*.py") if "__pycache__" not in p.parts]
    return sorted(files + ([root / "app_ui2.py"] if (root / "app_ui2.py").exists() else []))


def scan_tokens(root: pathlib.Path, allow: dict | None = None) -> list[str]:
    allow = TOKEN_ALLOWLIST if allow is None else allow
    out: list[str] = []
    for f in _ui2_product_files(root):
        rel = f.relative_to(root).as_posix()
        text = f.read_text(encoding="utf-8")
        for tok in FORBIDDEN_TOKENS:
            n = text.count(tok)                       # 子字串計數（比字界更嚴：`ui2_dev_surface`／`xui2_feedx` 也算）
            if n > allow.get((rel, tok), 0):
                out.append(f"{rel}: {tok} × {n}")
    return out


def test_ui2_product_has_no_fake_axis_or_dev_surface_identifiers():
    files = _ui2_product_files(ROOT)
    assert len(files) > 10 and (ROOT / "src/ui2/shell/app.py") in files          # 不空轉
    assert scan_tokens(ROOT) == []


def test_token_allowlist_is_exactly_the_documented_dead_css_and_not_stale():
    css = (ROOT / "src/ui2/shell/css.py").read_text(encoding="utf-8")
    assert css.count("ui2_dev") == TOKEN_ALLOWLIST[("src/ui2/shell/css.py", "ui2_dev")] == 2
    assert len(TOKEN_ALLOWLIST) == 1                                              # 白名單不得悄悄變長


@pytest.mark.parametrize("tok", FORBIDDEN_TOKENS)
@pytest.mark.parametrize("rel", ["src/ui2/shell/app.py", "src/ui2/views/market.py", "src/ui2/components/html.py", "app_ui2.py"])
def test_token_guard_has_teeth_injecting_any_identifier_turns_red(tmp_path, rel, tok):
    f = tmp_path / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f'X = "{tok}"\n', encoding="utf-8")
    got = scan_tokens(tmp_path)
    assert any(g.startswith(rel + ":") and tok in g for g in got), got


def test_token_guard_allowlist_has_a_ceiling_not_a_blanket(tmp_path):
    f = tmp_path / "src/ui2/shell/css.py"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("a ui2_dev\nb ui2_dev\n", encoding="utf-8")
    assert scan_tokens(tmp_path) == []                                            # 恰上限 2 處：放行
    f.write_text("a ui2_dev\nb ui2_dev\nc ui2_dev\n", encoding="utf-8")
    assert scan_tokens(tmp_path) != []                                            # 第 3 處：紅
    f.write_text("ui2_scenario\n", encoding="utf-8")
    assert scan_tokens(tmp_path) != []                                            # 白名單只給 ui2_dev，別的 token 在同檔照紅


# ── (3) 行為：殘留值／旗標被忽略（fail closed → 逐元素等同乾淨 Real）──────────────────
RESIDUE_SESSION = {"ui2_feed": "fake", "ui2_scenario": "loaded", "ui2_account": "signed_in", "ui2_dev": "1"}
RESIDUE_QUERY = {"ui2_dev": "1", "ui2_feed": "fake", "ui2_scenario": "cold", "ui2_account": "signed_out"}


@pytest.fixture
def offline_real(monkeypatch):
    """Real 讀取固定為『三個事實皆取不到』的快照：離線、確定性（兩次執行才可逐元素比對）。"""
    from src.services.ui2.real_canonical import RealFeedSnapshot
    from src.ui2.shell import app as shell
    monkeypatch.setattr(shell, "read_real_snapshot",
                        lambda days=None: RealFeedSnapshot.of(None, "OSError", None, "OSError", kbar_error="OSError", kbar_days=days or 20))
    return shell


def _run(session: dict | None = None, query: dict | None = None):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP_UI2), default_timeout=60)
    for k, v in (session or {}).items():
        at.session_state[k] = v
    for k, v in (query or {}).items():
        at.query_params[k] = v
    return at.run(timeout=60)


def _pages(at) -> dict[str, list[str]]:
    out = {}
    for p in PAGE_IDS:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        assert not at.exception, (p, at.exception)
        out[p] = [m.value for m in at.markdown]
    return out


def residue_violations(clean, dirty) -> list[str]:
    """判定器（行為測試與突變 teeth 共用）：殘留 run 的五頁 markdown 必須逐元素等於乾淨 run；無 selectbox／expander 差異；只有 Real 標示。"""
    out: list[str] = []
    if len(dirty.selectbox) != 0:
        out.append(f"殘留值喚出了 {len(dirty.selectbox)} 個 selectbox（開發面）")
    cp, dp = _pages(clean), _pages(dirty)
    for p in PAGE_IDS:
        if cp[p] != dp[p]:
            out.append(f"{p}: 殘留值改變了輸出")
        blob = "\n".join(dp[p])
        if REAL_PREVIEW_BANNER_TEXT not in blob:
            out.append(f"{p}: 缺 Real 標示")
        if PREVIEW_BANNER_TEXT in blob or "FAKE" in re.sub(r"<style.*?</style>", "", blob, flags=re.S):
            out.append(f"{p}: 出現 FAKE 標示")
        if 'data-ui2-scenario="real"' not in blob:
            out.append(f"{p}: 非 Real 軸")
    if [e.label for e in clean.expander] != [e.label for e in dirty.expander]:
        out.append("expander 不同")
    return out


def test_clean_real_entry_has_no_controls_and_only_the_real_axis(offline_real):
    at = _run()
    assert not at.exception and len(at.selectbox) == 0
    for p in PAGE_IDS:
        at.radio(key="ui2_page").set_value(p).run(timeout=60)
        blob = "\n".join(m.value for m in at.markdown)
        assert REAL_PREVIEW_BANNER_TEXT in blob and 'data-ui2-scenario="real"' in blob, p
        assert 'data-ui2-scenario="' + "real" + '"' in blob and not re.search(r'data-ui2-scenario="(?!real")', blob), p
        assert "FAKE" not in re.sub(r"<style.*?</style>", "", blob, flags=re.S), p
        assert 'data-ui2-dev="1"' not in blob and "開發／測試工具" not in re.sub(r"<style.*?</style>", "", blob, flags=re.S), p
    assert not {"ui2_feed", "ui2_scenario", "ui2_account"} & set(at.session_state.filtered_state)


def test_residual_session_values_are_ignored(offline_real):
    assert residue_violations(_run(), _run(session=RESIDUE_SESSION)) == []


def test_ui2_dev_flag_and_residual_query_params_are_ignored(offline_real):
    assert residue_violations(_run(), _run(query=RESIDUE_QUERY)) == []


def test_session_and_query_residue_together_are_ignored(offline_real):
    assert residue_violations(_run(), _run(session=RESIDUE_SESSION, query=RESIDUE_QUERY)) == []


def test_every_fake_scenario_and_account_value_is_ignored(offline_real):
    from shared.ui2_contract.pages import ACCOUNT_IDS, SCENARIO_IDS
    clean = _run()
    for sc in SCENARIO_IDS:
        assert residue_violations(clean, _run(session={"ui2_feed": "fake", "ui2_scenario": sc})) == [], sc
    for acct in ACCOUNT_IDS:
        assert residue_violations(clean, _run(session={"ui2_feed": "fake", "ui2_account": acct}, query={"ui2_dev": "1"})) == [], acct


def test_real_failure_never_falls_back_to_fake_even_with_fake_residue(monkeypatch):
    """C 類（沿用 d2a ④ 的精神）：Real 讀取整體失敗＋FAKE 殘留 → 仍是降級警示，不是 FAKE。"""
    from src.ui2.shell import app as shell

    def boom(days=None):
        raise RuntimeError("secret-token")
    monkeypatch.setattr(shell, "read_real_snapshot", boom)
    at = _run(session=RESIDUE_SESSION, query=RESIDUE_QUERY)
    blob = "\n".join(m.value for m in at.markdown)
    assert not at.exception and 'data-ui2-degraded="1"' in blob and "secret-token" not in blob
    assert PREVIEW_BANNER_TEXT not in blob and "FAKE" not in re.sub(r"<style.*?</style>", "", blob, flags=re.S)
    assert 'data-ui2-scenario="real"' in blob


# ── (4) 突變 teeth：把 fail-open 接回去，判定必須轉紅 ──────────────────────────────
def _fail_open(monkeypatch, shell, honor):
    """模擬舊行為：只要 session／query 殘留要求 FAKE，就改走 FAKE 夾具（＝fail-open）。`honor(st)` 決定是否採信殘留。"""
    from shared.ui2_contract.pages import ACCOUNT_SIGNED_IN
    from src.services.ui2.preview_feed import DEFAULT_SCENARIO, get_preview_page_vm
    orig = shell.get_real_page_vm

    def vm(page_id, snap, *, mode=None):
        st = shell.st
        if honor(st):
            return get_preview_page_vm(page_id, st.session_state.get("ui2_scenario", DEFAULT_SCENARIO), mode=mode,
                                       account=st.session_state.get("ui2_account", ACCOUNT_SIGNED_IN))
        return orig(page_id, snap, mode=mode)
    monkeypatch.setattr(shell, "get_real_page_vm", vm)


def test_teeth_honoring_residual_session_feed_turns_the_check_red(offline_real, monkeypatch):
    _fail_open(monkeypatch, offline_real, lambda st: st.session_state.get("ui2_feed") == "fake")
    assert residue_violations(_run(), _run(session=RESIDUE_SESSION)) != []


def test_teeth_honoring_dev_query_flag_turns_the_check_red(offline_real, monkeypatch):
    _fail_open(monkeypatch, offline_real, lambda st: st.query_params.get("ui2_dev") == "1")
    assert residue_violations(_run(), _run(query=RESIDUE_QUERY)) != []


def test_teeth_a_revived_dev_surface_turns_the_check_red(offline_real, monkeypatch):
    """突變：殼在 `?ui2_dev=1` 時多畫一個 selectbox（舊開發面）→ 判定紅。（`app_ui2.py` 取的是套件匯出的 `src.ui2.shell.run`。）"""
    import src.ui2.shell as pkg
    orig = pkg.run

    def run_with_dev(*a, **k):
        orig(*a, **k)
        if offline_real.st.query_params.get("ui2_dev") == "1":
            offline_real.st.selectbox("資料來源", ["fake", "real"], key="ui2_feed_dev_probe")
    monkeypatch.setattr(pkg, "run", run_with_dev)
    assert residue_violations(_run(), _run(query=RESIDUE_QUERY)) != []
