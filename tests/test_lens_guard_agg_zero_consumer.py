"""STK-LENS-GUARD-AGG（tests-only）— `system_action_aggregator` 全 repo「0 production consumer」守衛。

═══ 守什麼 ═══════════════════════════════════════════════════════════
`src/services/system_action_aggregator.py`（System Action Aggregator；L3 純函式）目前只被 tests／文件引用。
本守衛把「production 程式碼不得 import 它」變成機器可驗的事實：任何 production .py 一旦以下列形式觸及它，
CI 立刻紅燈（要開 Gate 就必須有意識地改本檔並附核准依據，與 `test_decision_digest_invariants_guard.py` C2 同精神）。

偵測形式（AST；比對以「模組路徑**任一段**等於 `system_action_aggregator`」為準，不做子字串比對）：
- `import src.services.system_action_aggregator`／`import system_action_aggregator`（含 `as` 別名）；
- `from src.services.system_action_aggregator import x`、`from .system_action_aggregator import x`
  （相對 import 以 `ImportFrom.module` 的段比對，不需解析套件位置）；
- `from src.services import system_action_aggregator`、`from . import system_action_aggregator`
  （from-import 的名稱）；
- 動態載入字串字面值：`importlib.import_module("…system_action_aggregator…")`、`__import__("…")`，
  另含 `importlib.util.spec_from_file_location`／`runpy.run_path`／`runpy.run_module` 的字串引數
  （把字串以 `.`／`/`／`\\` 切段後比對，故 `"src/services/system_action_aggregator.py"` 亦中）。

═══ production 範圍定義 ═══════════════════════════════════════════════
repo 根下遞迴所有 `.py`，**排除**：
- 頂層 `tests/`、`docs/`、`venv/`（只排頂層；更深層同名目錄如 `src/ui/tests/` 一律掃）；
- 任何以 `.` 開頭的目錄（`.git`、`.venv`、`.github`…）、`__pycache__`、`node_modules`、`site-packages`；
- 本模組自己（`src/services/system_action_aggregator.py`）。
其餘（`src/`、`shared/`、`scripts/`、`infra/`、`mcp_server/`、`tools/`、`app.py`、`app_ui2.py`、其他根目錄 .py）
全部納入。另有測試以 `git ls-files` 交叉驗證「已追蹤的 production .py ⊆ 掃描集合」，防止目錄排除規則悄悄吃掉檔案。

═══ 不守什麼（與既有守衛的分工）═══════════════════════════════════════
- 不守 `system_action_aggregator` 自身的內部 import（那是 `tests/test_system_action_aggregator*.py` 的職責）；
- 不守「別的 digest 家族模組」的 caller（那是 `test_decision_digest_invariants_guard.py` C2）；
- 不守分層（c3）／UI2 範圍純度（`test_ui2_guards.py`）。

═══ 已知繞過上限（本守衛**不是窮舉**，defense-in-depth）══════════════════
1. 動態字串若是「組出來的」（字串拼接、f-string、變數、`getattr`、`sys.modules[...]`）→ 掃不到。
2. `from src import services` 之後以屬性存取 `services.system_action_aggregator`（未經 import 陳述）→ 不偵測
   （該屬性在 `src.services` 套件上只有在某處已 import 過子模組後才存在，而那個 import 本身會被偵測）。
3. `from src.services import *`、`exec`／`eval` 內的 import 原始碼字串（非 import_module 形式）→ 不偵測。
4. 非 .py 的載入（shell／workflow YAML 呼叫 `python -m src.services.system_action_aggregator`）→ 不偵測。
5. 以「任一段等於」比對是保守寫法：`import foo.system_action_aggregator`（同名但別處的模組）也會被視為違規。
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

#: 被守的模組（短名＝最後一段；任何路徑段等於它即視為觸及）。
TARGET_SHORT = "system_action_aggregator"
TARGET_REL = "src/services/system_action_aggregator.py"

#: 只排除「頂層」這些目錄；更深層的同名目錄一律掃。
_SKIP_TOP_DIRS = frozenset({"tests", "docs", "venv"})
_SKIP_ANYWHERE = frozenset({"__pycache__", "node_modules", "site-packages"})   # 以及任何以 "." 開頭的目錄

#: 動態載入函式（取呼叫尾端名稱）。
_DYNAMIC_TAILS = frozenset({"import_module", "__import__", "spec_from_file_location", "run_path", "run_module"})
_SEGMENT_SPLIT = re.compile(r"[./\\]+")


def _skip_dir(rel_parts: tuple[str, ...]) -> bool:
    name = rel_parts[-1]
    if name.startswith(".") or name in _SKIP_ANYWHERE:
        return True
    return len(rel_parts) == 1 and name in _SKIP_TOP_DIRS


def iter_production_py(root: Path):
    """遞迴列出 root 下 production .py（排除規則見模組 docstring）。以相對路徑排序，輸出穩定。"""
    root = Path(root)
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        base = Path(dirpath).relative_to(root).parts
        dirnames[:] = sorted(d for d in dirnames if not _skip_dir(base + (d,)))
        found += [Path(dirpath) / fn for fn in filenames if fn.endswith(".py")]
    return sorted(found, key=lambda p: p.relative_to(root).as_posix())


def _segments(dotted: str) -> list[str]:
    return [s for s in _SEGMENT_SPLIT.split(dotted) if s]


def _hits_target(dotted: str) -> bool:
    """路徑任一段等於目標短名；`.py` 結尾的檔案路徑形式也視為（去掉最後一段的副檔名）。"""
    segs = _segments(dotted)
    if segs and segs[-1] == "py":
        segs = segs[:-1]
    return TARGET_SHORT in segs


def _callee_tail(call: ast.Call) -> str | None:
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return None


def find_aggregator_refs(source: str) -> list[str]:
    """純函式：回傳此原始碼觸及 aggregator 的描述清單（空＝沒有）。語法錯誤 → 讓 `SyntaxError` 往外拋（fail loud）。"""
    refs: list[str] = []
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, ast.Import):
            refs += [f"L{n.lineno}: import {a.name}" for a in n.names if _hits_target(a.name)]
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if mod and _hits_target(mod):
                refs.append(f"L{n.lineno}: from {'.' * n.level}{mod} import …")
            refs += [f"L{n.lineno}: from {'.' * n.level}{mod} import {a.name}"
                     for a in n.names if a.name == TARGET_SHORT]
        elif isinstance(n, ast.Call) and _callee_tail(n) in _DYNAMIC_TAILS:
            args = list(n.args) + [k.value for k in n.keywords]
            refs += [f"L{n.lineno}: {_callee_tail(n)}({a.value!r})"
                     for a in args if isinstance(a, ast.Constant) and isinstance(a.value, str) and _hits_target(a.value)]
    return refs


def scan_aggregator_consumers(root: Path) -> list[tuple[str, str]]:
    """掃 root 下 production .py，回傳 [(相對路徑, 描述)]。掃不動（語法／編碼錯誤）也算違規：不能宣稱沒 consumer。"""
    root = Path(root)
    hits: list[tuple[str, str]] = []
    for path in iter_production_py(root):
        rel = path.relative_to(root).as_posix()
        if rel == TARGET_REL:
            continue
        try:
            refs = find_aggregator_refs(path.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, ValueError) as exc:
            hits.append((rel, f"UNPARSEABLE:{type(exc).__name__}"))
            continue
        hits += [(rel, r) for r in refs]
    return hits


# ════════════════════════════════════════════════════════════════════
# 真 repo：0 production consumer
# ════════════════════════════════════════════════════════════════════
def test_target_module_exists():
    assert (REPO / TARGET_REL).is_file(), f"被守模組不存在（改名／搬家須同步本守衛）：{TARGET_REL}"


def test_real_repo_has_zero_production_consumer():
    hits = scan_aggregator_consumers(REPO)
    assert hits == [], (
        "system_action_aggregator 出現 production consumer（Single Action Authority 接線屬 Gate 事項，"
        "須有意識修改本守衛並附核准依據）：" + repr(hits))


def test_scan_scope_is_sane_on_real_repo():
    """範圍健全性：掃得到代表性 production 檔、掃不到 tests／docs，且數量不是空集合。"""
    rels = {p.relative_to(REPO).as_posix() for p in iter_production_py(REPO)}
    assert len(rels) > 100
    for must in ("app.py", "app_ui2.py", "src/services/ui2/market_lens.py", "shared/system_action_contract.py",
                 TARGET_REL):
        assert must in rels, f"掃描範圍漏掉：{must}"
    assert not any(r.startswith(("tests/", "docs/")) for r in rels)
    assert not any(part.startswith(".") or part == "__pycache__" for r in rels for part in r.split("/"))


def test_scan_scope_covers_every_git_tracked_production_py():
    """交叉驗證：`git ls-files` 的 production .py（扣掉頂層 tests／docs）必須全在掃描集合內。"""
    try:
        out = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "--", "*.py"], capture_output=True,
                             check=True, timeout=60).stdout.decode("utf-8")
    except (OSError, subprocess.SubprocessError) as exc:                       # 無 git／非 git 工作樹 → 無法交叉驗證
        pytest.skip(f"NV：git ls-files 不可用（{type(exc).__name__}）；其餘範圍測試仍有效")
    tracked = {p for p in out.split("\0") if p and p.split("/")[0] not in _SKIP_TOP_DIRS}
    scanned = {p.relative_to(REPO).as_posix() for p in iter_production_py(REPO)}
    assert tracked, "git ls-files 沒有回傳任何 production .py（異常）"
    assert tracked <= scanned, f"已追蹤但未被掃描的 production .py：{sorted(tracked - scanned)}"


# ════════════════════════════════════════════════════════════════════
# 負控：合成目錄樹（拔掉偵測邏輯 ⇒ 這裡轉紅）
# ════════════════════════════════════════════════════════════════════
_VIOLATING_FORMS = {
    "import_abs": "import src.services.system_action_aggregator\n",
    "import_alias": "import src.services.system_action_aggregator as sa\n",
    "import_toplevel": "import system_action_aggregator\n",
    "from_abs": "from src.services.system_action_aggregator import aggregate_judged\n",
    "from_abs_star": "from src.services.system_action_aggregator import *\n",
    "from_pkg_name": "from src.services import system_action_aggregator\n",
    "from_pkg_name_alias": "from src.services import system_action_aggregator as sa\n",
    "from_relative_module": "from .system_action_aggregator import judged_count\n",
    "from_relative_dotdot": "from ..services.system_action_aggregator import judged_count\n",
    "from_relative_name": "from . import system_action_aggregator\n",
    "importlib_literal": "import importlib\nm = importlib.import_module('src.services.system_action_aggregator')\n",
    "importlib_relative_literal":
        "import importlib\nm = importlib.import_module('.system_action_aggregator', package='src.services')\n",
    "dunder_import_literal": "m = __import__('src.services.system_action_aggregator')\n",
    "spec_from_file_literal":
        "import importlib.util\ns = importlib.util.spec_from_file_location('x', 'src/services/system_action_aggregator.py')\n",
    "runpy_literal": "import runpy\nrunpy.run_path('src/services/system_action_aggregator.py')\n",
    "nested_in_function": "def f():\n    from src.services import system_action_aggregator\n    return system_action_aggregator\n",
}
_CLEAN_SOURCE = (
    "from __future__ import annotations\n"
    "from shared import system_action_contract as C\n"
    "import importlib\n"
    "# system_action_aggregator 只出現在註解\n"
    "NAME = 'system_action_aggregator'\n"                       # 一般字串常數不算（不在動態 import 呼叫內）
    "m = importlib.import_module('shared.system_action_contract')\n"
)


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("form", sorted(_VIOLATING_FORMS))
def test_negative_control_each_import_form_is_flagged_in_production_tree(tmp_path, form):
    _write(tmp_path, "src/services/clean.py", _CLEAN_SOURCE)
    assert scan_aggregator_consumers(tmp_path) == []                             # 乾淨樹先確認綠
    _write(tmp_path, "src/ui/offender.py", _VIOLATING_FORMS[form])
    hits = scan_aggregator_consumers(tmp_path)
    assert [h[0] for h in hits] and all(h[0] == "src/ui/offender.py" for h in hits), (form, hits)


@pytest.mark.parametrize("rel", ["app.py", "app_ui2.py", "shared/x.py", "scripts/job.py", "infra/y.py",
                                 "mcp_server/z.py", "tools/t.py", "src/ui/tests/inner.py", "other_root_module.py"])
def test_negative_control_every_production_location_is_scanned(tmp_path, rel):
    _write(tmp_path, rel, "from src.services import system_action_aggregator\n")
    assert [h[0] for h in scan_aggregator_consumers(tmp_path)] == [rel]


@pytest.mark.parametrize("rel", ["tests/test_x.py", "tests/sub/helper.py", "docs/note.py", "venv/lib/m.py",
                                 ".git/hooks/h.py", ".venv/lib/m.py", "src/__pycache__/c.py",
                                 "node_modules/pkg/i.py", TARGET_REL])
def test_negative_control_excluded_locations_are_not_violations(tmp_path, rel):
    _write(tmp_path, rel, "from src.services import system_action_aggregator\nimport system_action_aggregator\n")
    assert scan_aggregator_consumers(tmp_path) == []


def test_negative_control_clean_tree_is_green_and_empty_tree_is_green(tmp_path):
    assert scan_aggregator_consumers(tmp_path) == []
    _write(tmp_path, "src/a.py", _CLEAN_SOURCE)
    _write(tmp_path, "app.py", "import os\n")
    assert scan_aggregator_consumers(tmp_path) == []


def test_negative_control_unparseable_production_file_fails_loud(tmp_path):
    _write(tmp_path, "src/broken.py", "def (:\n")
    hits = scan_aggregator_consumers(tmp_path)
    assert hits and hits[0][0] == "src/broken.py" and hits[0][1].startswith("UNPARSEABLE")


@pytest.mark.parametrize("benign", [
    "import system_action_aggregator_other_thing\n",          # 不是整段相等 → 不誤傷
    "from shared import system_action_contract\n",
    "import src.services.system_action\n",
    "x = importlib.import_module('shared.system_action_contract')\n",
    "x = foo('src.services.system_action_aggregator')\n",       # 非動態 import 函式的字串 → 不算
])
def test_scanner_does_not_flag_unrelated_names(benign):
    assert find_aggregator_refs(benign) == []


def test_find_refs_on_unparseable_source_raises():
    with pytest.raises(SyntaxError):
        find_aggregator_refs("def (:\n")
