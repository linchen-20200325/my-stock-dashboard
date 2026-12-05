"""靜態守衛：三支每日資料 cron 不得直接 push main，須經 scripts/publish_data_pr.py。"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"
CRONS = {
    "update_macro_history.yml": "macro-history",
    "update_sector_flow.yml": "sector-flow",
    "update_macro_forward_test.yml": "macro-forward-test",
    # P1 S1（客戶 r47 條件式批准）：官方 FMTQIK 快取。**無 schedule、僅 workflow_dispatch**（見下方 DISPATCH_ONLY 與其專屬斷言）；
    # 其餘發布規則（無裸 push、concurrency、job 權限、fetch-depth、GH_TOKEN、dry_run、paths 不重疊）與三支 cron 同一套檢查。
    "update_official_twse_cache.yml": "official-twse",
}
#: 刻意**不排程**的 workflow（只能手動 dispatch）。⚠️ 這不是放寬：上面 CRONS 的每一項檢查對它們全部照跑，這裡只是**額外**要求「沒有 schedule」。
DISPATCH_ONLY = frozenset({"update_official_twse_cache.yml"})
# 精確兩項：不得有 actions: write（本流程不 dispatch；dispatch 的 checks 不符合 required checks）
NEED_PERMS = {"contents": "write", "pull-requests": "write"}


def _code_lines(text: str) -> str:
    """去掉 YAML 註解行（歷史註解可提 git push 字樣）。"""
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))


def _job_permissions(code: str) -> dict[str, str]:
    """取 job 層（4 空白縮排）`permissions:` 區塊的 key: value（不依賴 yaml）。"""
    m = re.search(r"^    permissions:[ \t]*\n((?:      [A-Za-z-]+:[ \t]*\S+.*\n)+)", code, re.M)
    if not m:
        return {}
    return {k: v for k, v in re.findall(r"^      ([A-Za-z-]+):[ \t]*(\S+)", m.group(1), re.M)}


def violations(name: str, text: str) -> list[str]:
    code = _code_lines(text) + "\n"
    out = []
    if re.search(r"\bgit\s+push\b", code):
        out.append("含裸 git push")
    if "scripts/publish_data_pr.py" not in code:
        out.append("未呼叫 publish helper")
    job = CRONS[name]
    if not re.search(rf"^concurrency:[ \t]*\n  group: data-publish-{re.escape(job)}[ \t]*\n"
                     r"  cancel-in-progress: false[ \t]*$", code, re.M):
        out.append("concurrency 不符")
    perms = _job_permissions(code)
    if perms != NEED_PERMS:
        out.append(f"job permissions 必須恰為 {NEED_PERMS}，實際 {perms}")
    nc = re.sub(r"[ \t]#.*$", "", code, flags=re.M)  # 去行內註解（權限行註解會提到 actions: write）
    if re.search(r"\bactions:\s*write\b", nc):
        out.append("含 actions: write")
    if re.search(r"\bgh\s+workflow\b|workflow_dispatch\s*\)|/dispatches", nc):
        out.append("含 gh workflow／dispatch 呼叫")
    if "write-all" in code:
        out.append("write-all")
    if re.search(r"^permissions:", code, re.M):
        out.append("不應有 workflow 層 permissions（改 job 層最小授權）")
    if not re.search(r"uses: actions/checkout@\S+[ \t]*\n\s+with:[ \t]*\n\s+fetch-depth: 0\b", code):
        out.append("checkout 缺 fetch-depth: 0")
    if not re.search(r"GH_TOKEN: \$\{\{ secrets\.GITHUB_TOKEN \}\}", code):
        out.append("發布步驟缺 GH_TOKEN")
    if not re.search(r"^      (publish_)?dry_run:", code, re.M):
        out.append("缺 dry_run input")
    return out


@pytest.mark.parametrize("name", sorted(CRONS))
def test_workflow_ok(name):
    assert violations(name, (WF / name).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("name", sorted(CRONS))
def test_mutation_guard_turns_red(name):
    """突變驗證：裸 push、actions: write、dispatch、concurrency/fetch-depth/helper 被拿掉，守衛必須轉紅。"""
    text = (WF / name).read_text(encoding="utf-8")
    assert violations(name, text + "\n      - run: git push\n")
    assert violations(name, text.replace("    permissions:\n", "    permissions:\n      actions: write\n", 1))
    assert violations(name, text + "\n      - run: gh workflow run pr-check.yml --ref x\n")
    assert violations(name, text.replace("cancel-in-progress: false", "cancel-in-progress: true", 1))
    assert violations(name, text.replace("fetch-depth: 0", "fetch-depth: 1", 1))
    assert violations(name, text.replace("scripts/publish_data_pr.py", "scripts/x.py"))


def _helper_paths(text: str) -> list[str]:
    code = _code_lines(text).replace("\\\n", " ")
    m = re.search(r"--paths\s+(.*?)\s+--commit-msg", code, re.S)
    return m.group(1).split() if m else []


def test_job_paths_do_not_overlap():
    """三個 job 的 --paths 互不重疊（不得互相吃掉對方檔案）。"""
    allp = {n: _helper_paths((WF / n).read_text(encoding="utf-8")) for n in CRONS}
    assert all(allp.values())
    items = [(n, p) for n, ps in allp.items() for p in ps]
    for i, (n1, a) in enumerate(items):
        for n2, b in items[i + 1:]:
            if n1 == n2:
                continue
            assert not (a == b or a.startswith(b.rstrip("/") + "/") or b.startswith(a.rstrip("/") + "/")), (n1, a, n2, b)


def test_macro_history_paths_cover_all_fetchers_and_metadata():
    """macro-history 的明確 --paths 必須涵蓋 FETCHERS 各表 parquet + metadata.json（新增 dataset 漏列即紅）。"""
    src = (WF.parents[1] / "scripts" / "update_macro_history.py").read_text(encoding="utf-8")
    block = src[src.index("\nFETCHERS = {"):]
    block = block[:block.index("\n}\n")]
    names = re.findall(r'^    "(\w+)": \(', block, re.M)
    assert names
    paths = set(_helper_paths((WF / "update_macro_history.yml").read_text(encoding="utf-8")))
    assert {f"data_cache/{n}.parquet" for n in names} | {"data_cache/metadata.json", "data_cache/macro_last_good/"} == paths


# ── 腳本實際寫入位置 vs --paths（D1：腳本新增寫入位置而 workflow 沒列 → 紅）──
_LIT = re.compile(r"data_cache/[A-Za-z0-9_./-]+")
ROOT = WF.parents[1]


def _covers(paths: list[str], lit: str) -> bool:
    lit = lit.rstrip("/")
    return any(lit == p.rstrip("/") or lit.startswith(p.rstrip("/") + "/") for p in paths)


def _durable_dirs() -> list[str]:
    src = (ROOT / "src" / "data" / "macro" / "macro_core.py").read_text(encoding="utf-8")
    m = re.search(r'^_MACRO_DURABLE_DIR\s*=\s*_os\.path\.join\("data_cache",\s*"([^"]+)"\)', src, re.M)
    assert m, "macro_core._MACRO_DURABLE_DIR 定義改了，請同步此測試"
    return [f"data_cache/{m.group(1)}"]


def _forward_dirs() -> list[str]:
    src = (ROOT / "shared" / "macro_forward_test_schema.py").read_text(encoding="utf-8")
    m = re.search(r'^MACRO_FWD_TEST_RELPATH[^=]*=\s*\(([^)]*)\)', src, re.M)
    assert m
    parts = re.findall(r'"([^"]+)"', m.group(1))
    return ["/".join(parts[:-1])]  # 檔案所在目錄


def uncovered_writes(yml_text: str, script: str, extra: list[str]) -> list[str]:
    paths = _helper_paths(yml_text)
    lits = set(_LIT.findall((ROOT / "scripts" / script).read_text(encoding="utf-8"))) | set(extra)
    return sorted(l for l in lits if not _covers(paths, l))


def test_macro_history_paths_cover_all_script_written_locations():
    text = (WF / "update_macro_history.yml").read_text(encoding="utf-8")
    assert uncovered_writes(text, "update_macro_history.py", _durable_dirs()) == []
    assert "data_cache/macro_last_good" in _durable_dirs()[0]


def test_sector_flow_paths_cover_all_script_written_locations():
    text = (WF / "update_sector_flow.yml").read_text(encoding="utf-8")
    assert uncovered_writes(text, "update_sector_flow.py", []) == []


def test_forward_test_paths_cover_store_location():
    text = (WF / "update_macro_forward_test.yml").read_text(encoding="utf-8")
    paths = _helper_paths(text)
    assert all(_covers(paths, d) for d in _forward_dirs()), (paths, _forward_dirs())


def test_mutation_missing_durable_dir_turns_red():
    text = (WF / "update_macro_history.yml").read_text(encoding="utf-8")
    mutated = text.replace("            data_cache/macro_last_good/ \\\n", "")
    assert mutated != text
    assert uncovered_writes(mutated, "update_macro_history.py", _durable_dirs())
    # 腳本新增一個 workflow 沒列的寫入位置 → 紅
    assert uncovered_writes(text, "update_macro_history.py", _durable_dirs() + ["data_cache/new_dir"]) == ["data_cache/new_dir"]


# ═════════════ P1 S1：dispatch-only workflow（無 schedule、dry_run 預設 true、dry run 不得發布）═════════════
def _on_triggers(text: str) -> set[str]:
    """頂層 `on:` 區塊下的觸發器名稱（2 空白縮排的 key）。"""
    code = _code_lines(text) + "\n"
    m = re.search(r"^on:[ \t]*\n((?:[ \t]+\S.*\n|[ \t]*\n)+)", code, re.M)
    if not m:
        return set()
    return set(re.findall(r"^  ([A-Za-z_]+):", m.group(1), re.M))


def dispatch_only_violations(text: str) -> list[str]:
    code = _code_lines(text) + "\n"
    out = []
    if _on_triggers(text) != {"workflow_dispatch"}:
        out.append(f"觸發器必須恰為 workflow_dispatch，實際 {sorted(_on_triggers(text))}")
    if re.search(r"^\s*-?\s*cron:", code, re.M) or re.search(r"^\s*schedule:", code, re.M):
        out.append("含 schedule／cron")
    if not re.search(r"^      dry_run:[ \t]*\n(?:        .*\n)*?        default: 'true'[ \t]*$", code, re.M):
        out.append("dry_run input 預設值必須是 'true'")
    # 發布步驟必須只在 dry_run == 'false' 時執行
    pub = re.search(r"- name: Publish via data PR[^\n]*\n((?:        .*\n|\n)+)", code)
    if not pub or "github.event.inputs.dry_run == 'false'" not in pub.group(1):
        out.append("發布步驟未以 dry_run == 'false' 為條件（dry run 不得發布）")
    # 取數步驟預設帶 --dry-run；只有明確 'false' 才拿掉
    if not re.search(r'ARGS="--dry-run"\n\s+if \[ "\$DRY_RUN" = "false" \]; then ARGS=""; fi', code):
        out.append("取數步驟必須預設 --dry-run，只有 DRY_RUN=false 才拿掉")
    return out


@pytest.mark.parametrize("name", sorted(DISPATCH_ONLY))
def test_dispatch_only_workflow_ok(name):
    assert dispatch_only_violations((WF / name).read_text(encoding="utf-8")) == []
    assert name in CRONS            # 同時受上面三支 cron 的全部發布檢查（沒有被排除）


@pytest.mark.parametrize("name", sorted(DISPATCH_ONLY))
def test_dispatch_only_mutation_guard_turns_red(name):
    text = (WF / name).read_text(encoding="utf-8")
    # 加 schedule／加其他觸發器／改預設值／拿掉發布條件／拿掉預設 dry-run，守衛必須轉紅
    assert dispatch_only_violations(text.replace("on:\n  workflow_dispatch:", "on:\n  schedule:\n    - cron: '0 9 * * 1-5'\n  workflow_dispatch:", 1))
    assert dispatch_only_violations(text.replace("on:\n  workflow_dispatch:", "on:\n  push:\n  workflow_dispatch:", 1))
    assert dispatch_only_violations(text.replace("on:\n  workflow_dispatch:", "on:\n  pull_request:\n  workflow_dispatch:", 1))
    assert dispatch_only_violations(text.replace("default: 'true'", "default: 'false'", 1))
    assert dispatch_only_violations(text.replace("github.event.inputs.dry_run == 'false' && steps.pending", "steps.pending", 1))
    assert dispatch_only_violations(text.replace('ARGS="--dry-run"', 'ARGS=""', 1))
    assert dispatch_only_violations(text + "\n  schedule:\n")


def test_dispatch_only_check_does_not_misfire_on_the_three_real_crons():
    """對照組：三支真的排程 workflow 必須被判為「不是 dispatch-only」（證明檢查有分辨力，不是恆綠）。"""
    for name in ("update_macro_history.yml", "update_sector_flow.yml", "update_macro_forward_test.yml"):
        assert dispatch_only_violations((WF / name).read_text(encoding="utf-8")), name


def test_official_twse_paths_cover_the_store_locations():
    from src.data.stock.official_cache_store import CACHE_FILENAME_FMTQIK, DEFAULT_CACHE_DIR, LEDGER_FILENAME_FMTQIK
    paths = _helper_paths((WF / "update_official_twse_cache.yml").read_text(encoding="utf-8"))
    rel_dir = DEFAULT_CACHE_DIR.relative_to(ROOT).as_posix()
    assert paths == ["data_cache/official/"] and rel_dir == "data_cache/official"
    from src.data.stock.official_cache_store import BODY_FILENAME_FMTQIK
    for fn in (CACHE_FILENAME_FMTQIK, LEDGER_FILENAME_FMTQIK, BODY_FILENAME_FMTQIK):
        assert _covers(paths, f"{rel_dir}/{fn}")
    mutated = [p for p in paths if p != "data_cache/official/"]
    assert not _covers(mutated, f"{rel_dir}/{CACHE_FILENAME_FMTQIK}")
    assert not _covers(mutated, f"{rel_dir}/{BODY_FILENAME_FMTQIK}")


# ═════════════ P1 S1（新增斷言）：dry_run input 必須是 type: choice、options 恰為 ['true','false']（順序釘住）、default 'true' ═════════════
def _dry_run_input(text: str) -> dict:
    """解析 `on.workflow_dispatch.inputs.dry_run` 區塊 → {'type': str|None, 'options': list[str]|None, 'default': str|None}。
    與本檔其他檢查同一種方式（以縮排切行的 regex，不依賴 yaml；縮排：inputs 的 key 為 6 空白、其屬性為 8 空白、options 的清單項為 10 空白）。"""
    code = _code_lines(text) + "\n"
    m = re.search(r"^      dry_run:[ \t]*\n((?:        .*\n|[ \t]*\n)+)", code, re.M)
    if not m:
        return {"type": None, "options": None, "default": None}
    block = m.group(1)

    def _scalar(key: str) -> str | None:
        found = re.search(rf"^        {key}:[ \t]*(.+?)[ \t]*$", block, re.M)
        if not found:
            return None
        return found.group(1).strip().strip("'\"")
    opts = re.search(r"^        options:[ \t]*\n((?:          -[ \t]*.+\n)+)", block, re.M)
    options = None if not opts else [i.strip().strip("'\"") for i in re.findall(r"^          -[ \t]*(.+?)[ \t]*$", opts.group(1), re.M)]
    return {"type": _scalar("type"), "options": options, "default": _scalar("default")}


@pytest.mark.parametrize("name", sorted(DISPATCH_ONLY))
def test_dispatch_only_dry_run_input_is_a_choice_of_true_false_defaulting_to_true(name):
    got = _dry_run_input((WF / name).read_text(encoding="utf-8"))
    assert got["type"] == "choice"
    assert got["options"] == ["true", "false"]            # 恰兩項、順序釘住（預設值的選項在前）
    assert got["default"] == "true"


@pytest.mark.parametrize("name", sorted(DISPATCH_ONLY))
def test_dry_run_input_check_has_discriminating_power(name):
    """對照組：type 拿掉／改型別、options 多一項／少一項／換序／改值、default 改掉，這支解析檢查必須能看出差別（證明不是恆綠）。"""
    text = (WF / name).read_text(encoding="utf-8")
    ok = _dry_run_input(text)
    assert ok == {"type": "choice", "options": ["true", "false"], "default": "true"}
    assert _dry_run_input(text.replace("        type: choice\n", "", 1))["type"] is None
    assert _dry_run_input(text.replace("type: choice", "type: string", 1))["type"] == "string"
    assert _dry_run_input(text.replace("          - 'false'\n", "          - 'false'\n          - 'maybe'\n", 1))["options"] == ["true", "false", "maybe"]
    assert _dry_run_input(text.replace("          - 'false'\n", "", 1))["options"] == ["true"]
    assert _dry_run_input(text.replace("          - 'true'\n          - 'false'\n", "          - 'false'\n          - 'true'\n", 1))["options"] == ["false", "true"]
    assert _dry_run_input(text.replace("        options:\n          - 'true'\n          - 'false'\n", "", 1))["options"] is None
    assert _dry_run_input(text.replace("default: 'true'", "default: 'false'", 1))["default"] == "false"


# ═════════════ O-1314-d3 S1／S2（新增斷言；與本檔其他檢查同一種「縮排 regex、不依賴 yaml」）═════════════
_OFFICIAL_WF = "update_official_twse_cache.yml"


def _step_block(text: str, name_prefix: str) -> str | None:
    """取 `- name: <name_prefix>…` 那個 step 的內容（步驟本身 6 空白縮排；其屬性 8 空白以上）。找不到＝None。"""
    code = _code_lines(text) + "\n"
    m = re.search(rf"^      - name: {re.escape(name_prefix)}[^\n]*\n((?:        .*\n|[ \t]*\n)+)", code, re.M)
    return m.group(1) if m else None


def official_fetch_step_violations(text: str) -> list[str]:
    out = []
    fetch = _step_block(text, "Update official FMTQIK cache")
    pending = _step_block(text, "Check for an unmerged data PR")
    if fetch is None:
        return ["找不到取數步驟（Update official FMTQIK cache）"]
    # S1：取數步驟不得取用任何 secrets（取數只走公開 OpenAPI，不帶憑證）
    if "secrets." in fetch:
        out.append("取數步驟含 secrets.（取數不得帶任何憑證）")
    # S2：取數步驟條件靜態釘住：必須含 steps.pending.outputs.open == '0'，且 pending 檢查步驟存在並真的查開啟中的資料 PR
    cond = re.search(r"^        if: (.*)$", fetch, re.M)
    if not cond or "steps.pending.outputs.open == '0'" not in cond.group(1):
        out.append("取數步驟條件未含 steps.pending.outputs.open == '0'")
    if pending is None:
        out.append("缺 pending 檢查步驟（Check for an unmerged data PR）")
    else:
        if not re.search(r"^        id: pending$", pending, re.M):
            out.append("pending 檢查步驟缺 id: pending")
        if "gh pr list --state open --head auto/data-official-twse" not in pending:
            out.append("pending 檢查步驟沒有查開啟中的 auto/data-official-twse PR")
    return out


def test_official_fetch_step_has_no_secrets_and_is_gated_by_the_pending_check():
    assert official_fetch_step_violations((WF / _OFFICIAL_WF).read_text(encoding="utf-8")) == []


def test_official_fetch_step_guard_has_teeth():
    text = (WF / _OFFICIAL_WF).read_text(encoding="utf-8")
    assert official_fetch_step_violations(text) == []
    # S1 負控：取數步驟加入 secrets 環境變數
    with_secret = text.replace("          DRY_RUN: ${{ github.event.inputs.dry_run }}\n",
                               "          DRY_RUN: ${{ github.event.inputs.dry_run }}\n          FINMIND_TOKEN: ${{ secrets.X }}\n", 1)
    assert with_secret != text and any("secrets." in v for v in official_fetch_step_violations(with_secret))
    # S2 負控：條件改 true／改成別的值／拿掉 pending 條件／移除 pending 步驟／pending 步驟不再查 PR
    cond = "        if: ${{ github.event.inputs.dry_run != 'false' || steps.pending.outputs.open == '0' }}\n"
    assert cond in text
    for label, mutated in (("cond_true", text.replace(cond, "        if: ${{ true }}\n", 1)),
                           ("cond_open_is_not_zero", text.replace("steps.pending.outputs.open == '0'", "steps.pending.outputs.open != '0'", 1)),
                           ("cond_dropped", text.replace(cond, "", 1)),
                           ("pending_step_removed", re.sub(r"      - name: Check for an unmerged data PR.*?(?=\n      - name: Update official FMTQIK cache)", "", text, count=1, flags=re.S)),
                           ("pending_does_not_list_prs", text.replace("gh pr list --state open --head auto/data-official-twse", "echo skip", 1)),
                           ("pending_id_removed", text.replace("        id: pending\n", "", 1))):
        assert mutated != text, label
        assert official_fetch_step_violations(mutated), label

