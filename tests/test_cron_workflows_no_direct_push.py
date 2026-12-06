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
    # STK-TWSE-OPENAPI-AUTO PR1（客戶本人核准的精確差額 G5）：新的**每日**官方 TWSE workflow（schedule＋手動 dispatch）。與舊的手動 workflow 同 job 標籤、同分支、同 concurrency group；
    # 全部通用發布檢查照跑（G5 收緊），另有專屬的 `scheduled_daily_violations`（見檔尾）。舊 workflow 仍只在 DISPATCH_ONLY。
    "publish_official_twse_daily.yml": "official-twse",
}
#: 刻意**不排程**的 workflow（只能手動 dispatch）。⚠️ 這不是放寬：上面 CRONS 的每一項檢查對它們全部照跑，這裡只是**額外**要求「沒有 schedule」。
DISPATCH_ONLY = frozenset({"update_official_twse_cache.yml"})
#: STK-TWSE-OPENAPI-AUTO PR1：**有 schedule** 的每日 workflow（唯一一個；精確檔名）。它必須在 CRONS（通用發布檢查）且通過 `scheduled_daily_violations`。
SCHEDULED_DAILY = frozenset({"publish_official_twse_daily.yml"})
#: G6：允許「同寫 data_cache/official/」的**精確一對** workflow（舊手動＋新每日）。
OFFICIAL_PATH_PAIR = frozenset({"update_official_twse_cache.yml", "publish_official_twse_daily.yml"})
OFFICIAL_DATA_PATH = "data_cache/official/"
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
    # O-1342 (b)2：發布 helper 的 `--job` 與 pending 閘的 `--head` 必須與 CRONS 登記的 job 標籤**精確**對綁（不再是子字串：`--job official-twse-x`、`--head auto/data-official-twse-x`、
    # 或登記 A 卻呼叫 B 的 job 都轉紅）。`--job` 必須恰出現一次；`--head`（若有，pending 閘用）每一處都必須恰為 `auto/data-<job>`。
    jobs_called = re.findall(r"--job(?:[ \t]+|=)(\S+)", code)
    if jobs_called != [job]:
        out.append(f"發布 helper 的 --job 必須恰一次且等於 CRONS 登記的 {job!r}，實際 {jobs_called}")
    heads_used = re.findall(r"--head(?:[ \t]+|=)(\S+)", code)
    if any(h != f"auto/data-{job}" for h in heads_used):
        out.append(f"--head 必須恰為 auto/data-{job}，實際 {heads_used}")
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


def _paths_overlap(a: str, b: str) -> bool:
    return a == b or a.startswith(b.rstrip("/") + "/") or b.startswith(a.rstrip("/") + "/")


_CONCURRENCY_OFFICIAL = re.compile(r"^concurrency:[ \t]*\n  group: data-publish-official-twse[ \t]*\n  cancel-in-progress: false[ \t]*$", re.M)


def _official_pair_is_exact(n1: str, n2: str, allp: dict[str, list[str]], texts: dict[str, str]) -> bool:
    """G6 的窄例外條件：恰為（舊手動，新每日）這一對；兩者 job 標籤同為 official-twse、concurrency group 同為 data-publish-official-twse（cancel-in-progress=false）、
    各自 --paths 恰為 [data_cache/official/]。任何一項不符＝不豁免。"""
    if frozenset({n1, n2}) != OFFICIAL_PATH_PAIR:
        return False
    if CRONS.get(n1) != "official-twse" or CRONS.get(n2) != "official-twse":
        return False
    for n in (n1, n2):
        if allp.get(n) != [OFFICIAL_DATA_PATH]:
            return False
        if not _CONCURRENCY_OFFICIAL.search(_code_lines(texts[n]) + "\n"):
            return False
    return True


def overlap_violations(allp: dict[str, list[str]], texts: dict[str, str]) -> list[tuple]:
    """各 workflow 的 --paths 互不重疊；**唯一的例外**是 `OFFICIAL_PATH_PAIR` 這精確一對（見 `_official_pair_is_exact`）。純函式（負控見下方 G6 測試）。"""
    items = [(n, p) for n, ps in allp.items() for p in ps]
    out = []
    for i, (n1, a) in enumerate(items):
        for n2, b in items[i + 1:]:
            if n1 == n2 or not _paths_overlap(a, b):
                continue
            if a == b == OFFICIAL_DATA_PATH and _official_pair_is_exact(n1, n2, allp, texts):
                continue
            out.append((n1, a, n2, b))
    return out


def _real_overlap_inputs() -> tuple[dict[str, list[str]], dict[str, str]]:
    texts = {n: (WF / n).read_text(encoding="utf-8") for n in CRONS}
    return {n: _helper_paths(t) for n, t in texts.items()}, texts


def test_job_paths_do_not_overlap():
    """各 job 的 --paths 互不重疊（不得互相吃掉對方檔案）；唯一例外＝舊手動＋新每日這精確一對（G6，見 `overlap_violations`）。"""
    allp, texts = _real_overlap_inputs()
    assert all(allp.values())
    assert overlap_violations(allp, texts) == []


# ═════════════ STK-TWSE-OPENAPI-AUTO PR1 G6：精確一對重疊例外的負控 ═════════════
def test_g6_the_exact_pair_really_overlaps_so_the_exception_is_not_vacuous():
    allp, texts = _real_overlap_inputs()
    assert all(allp[n] == [OFFICIAL_DATA_PATH] for n in OFFICIAL_PATH_PAIR)          # 真的同路徑重疊
    strict = [(n1, a, n2, b) for i, (n1, a) in enumerate([(n, p) for n, ps in allp.items() for p in ps])
              for (n2, b) in [(n, p) for n, ps in allp.items() for p in ps][i + 1:] if n1 != n2 and _paths_overlap(a, b)]
    assert len(strict) == 1 and {strict[0][0], strict[0][2]} == set(OFFICIAL_PATH_PAIR)


def test_g6_a_third_workflow_on_the_same_path_turns_red():
    allp, texts = _real_overlap_inputs()
    allp["third.yml"] = [OFFICIAL_DATA_PATH]
    texts["third.yml"] = texts["update_official_twse_cache.yml"]
    assert overlap_violations(allp, texts)


def test_g6_a_third_workflow_on_a_subpath_turns_red():
    allp, texts = _real_overlap_inputs()
    allp["third.yml"] = ["data_cache/official/sub/"]
    texts["third.yml"] = texts["update_official_twse_cache.yml"]
    assert overlap_violations(allp, texts)


def test_g6_different_concurrency_group_between_the_pair_turns_red():
    allp, texts = _real_overlap_inputs()
    texts = dict(texts)
    texts["publish_official_twse_daily.yml"] = texts["publish_official_twse_daily.yml"].replace("group: data-publish-official-twse", "group: data-publish-official-twse-x", 1)
    assert overlap_violations(allp, texts)
    texts = dict(_real_overlap_inputs()[1])
    texts["update_official_twse_cache.yml"] = texts["update_official_twse_cache.yml"].replace("group: data-publish-official-twse", "group: other", 1)
    assert overlap_violations(allp, texts)


def test_g6_cancel_in_progress_true_inside_the_pair_turns_red():
    allp, texts = _real_overlap_inputs()
    texts = dict(texts)
    texts["publish_official_twse_daily.yml"] = texts["publish_official_twse_daily.yml"].replace("cancel-in-progress: false", "cancel-in-progress: true", 1)
    assert overlap_violations(allp, texts)


def test_g6_a_pair_member_with_paths_other_than_the_official_dir_turns_red():
    allp, texts = _real_overlap_inputs()
    a2 = {**allp, "publish_official_twse_daily.yml": ["data_cache/official/", "data_cache/other/"]}
    assert overlap_violations(a2, texts)
    a3 = {**allp, "publish_official_twse_daily.yml": ["data_cache/official/sub/"]}
    assert overlap_violations(a3, texts)                       # 子路徑與舊 workflow 的整個目錄重疊，但不是「兩者都恰為 data_cache/official/」
    a4 = {**allp, "update_official_twse_cache.yml": ["data_cache/"]}
    assert overlap_violations(a4, texts)


def test_g6_the_new_workflow_overlapping_any_other_cron_turns_red():
    allp, texts = _real_overlap_inputs()
    for other in ("update_macro_history.yml", "update_sector_flow.yml", "update_macro_forward_test.yml"):
        a2 = {**allp, "publish_official_twse_daily.yml": [OFFICIAL_DATA_PATH, allp[other][0]]}
        assert overlap_violations(a2, texts), other


def test_g6_job_label_mismatch_inside_the_pair_turns_red(monkeypatch):
    allp, texts = _real_overlap_inputs()
    monkeypatch.setitem(CRONS, "publish_official_twse_daily.yml", "official-twse-x")
    assert overlap_violations(allp, texts)


def test_g6_the_exception_applies_to_the_exact_pair_only_not_to_a_renamed_member():
    allp, texts = _real_overlap_inputs()
    allp = {("renamed.yml" if n == "publish_official_twse_daily.yml" else n): v for n, v in allp.items()}
    texts = {("renamed.yml" if n == "publish_official_twse_daily.yml" else n): t for n, t in texts.items()}
    assert overlap_violations(allp, texts)


_BINDING_MUTANTS = {
    # 檔名 → [(label, old, new)]；每一個都必須讓 `violations` 轉紅（O-1342 (b)2；W12／W20）
    "publish_official_twse_daily.yml": [
        ("job_suffix", "--job official-twse \\", "--job official-twse-x \\"),
        ("job_prefix_only", "--job official-twse \\", "--job official \\"),
        ("job_swapped_to_another_registered_label", "--job official-twse \\", "--job macro-history \\"),
        ("head_suffix", "--head auto/data-official-twse --json", "--head auto/data-official-twse-x --json"),
        ("head_other_job", "--head auto/data-official-twse --json", "--head auto/data-macro-history --json"),
    ],
    "update_official_twse_cache.yml": [
        ("job_suffix", "--job official-twse \\", "--job official-twse-x \\"),
        ("head_suffix", "--head auto/data-official-twse --json", "--head auto/data-official-twse-x --json"),
    ],
    "update_macro_history.yml": [("job_suffix", "--job macro-history ", "--job macro-history-x ")],
    "update_sector_flow.yml": [("job_swapped", "--job sector-flow \\", "--job macro-history \\")],
    "update_macro_forward_test.yml": [("job_suffix", "--job macro-forward-test \\", "--job macro-forward-test-x \\")],
}


@pytest.mark.parametrize("name", sorted(_BINDING_MUTANTS))
def test_o1342_job_and_head_are_bound_exactly_to_the_crons_label(name):
    text = (WF / name).read_text(encoding="utf-8")
    assert not any("--job" in v or "--head" in v for v in violations(name, text))
    for label, old, new in _BINDING_MUTANTS[name]:
        assert text.count(old) == 1, (name, label, "守衛測試的錨點已不存在")
        mutated = text.replace(old, new, 1)
        assert mutated != text
        got = violations(name, mutated)
        assert any("--job" in v or "--head" in v for v in got), (name, label, got)


def test_o1342_a_crons_label_that_disagrees_with_the_called_job_turns_red(monkeypatch):
    """登記表（CRONS）改成別的標籤、workflow 不動：精確對綁必須轉紅（不是只看 workflow 內部自洽）。"""
    name = "publish_official_twse_daily.yml"
    text = (WF / name).read_text(encoding="utf-8")
    monkeypatch.setitem(CRONS, name, "official-twse-x")
    assert any("--job" in v for v in violations(name, text))


def test_o1342_a_second_job_flag_turns_red():
    name = "publish_official_twse_daily.yml"
    text = (WF / name).read_text(encoding="utf-8")
    assert any("--job" in v for v in violations(name, text + "\n      - run: python scripts/publish_data_pr.py --job official-twse\n"))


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


def official_fetch_step_violations(text: str, *, fetch_step: str = "Update official FMTQIK cache") -> list[str]:
    """`fetch_step` 預設＝舊手動 workflow 的取數步驟名（既有呼叫不變）；G8 以新每日 workflow 的步驟名再套用同一套檢查。"""
    out = []
    fetch = _step_block(text, fetch_step)
    pending = _step_block(text, "Check for an unmerged data PR")
    if fetch is None:
        return [f"找不到取數步驟（{fetch_step}）"]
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
        if not re.search(r"gh pr list --state open --head auto/data-official-twse(?=[ \t])", pending):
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



# ═════════════ STK-TWSE-OPENAPI-AUTO PR1：新每日 workflow 的專屬檢查（G5／G8）═════════════
# 與本檔其他檢查同一種方式（縮排 regex、不依賴 yaml）。通用發布檢查（`violations`）對它照跑（它在 CRONS）；這裡是**額外**的收緊：
# 觸發器恰 schedule＋workflow_dispatch、恰一行 cron、時刻 ≥ UTC 09:00 且分鐘非 0、schedule 視為真跑、pending 閘與發布條件保留、手動 dry_run 預設 'true'。
_DAILY_WF = "publish_official_twse_daily.yml"
_DAILY_FETCH_STEP = "Update official TWSE cache"
_DAILY_FETCH_IF = "${{ (github.event_name != 'schedule' && github.event.inputs.dry_run != 'false') || steps.pending.outputs.open == '0' }}"
_DAILY_PENDING_IF = "${{ github.event_name == 'schedule' || github.event.inputs.dry_run == 'false' }}"
_DAILY_PUBLISH_IF = ("${{ !cancelled() && (github.event_name == 'schedule' || github.event.inputs.dry_run == 'false') "
                     "&& steps.pending.outputs.open == '0' }}")
_DAILY_DRY_RUN_ENV = "DRY_RUN: ${{ github.event_name == 'schedule' && 'false' || github.event.inputs.dry_run }}"


def _step_if(block: str | None) -> str | None:
    if block is None:
        return None
    m = re.search(r"^        if: (.*)$", block, re.M)
    return m.group(1).strip() if m else None


def scheduled_daily_violations(text: str) -> list[str]:
    """G5：每日 workflow 的排程／觸發器／真跑語意檢查（回違規清單；空＝合規）。"""
    code = _code_lines(text) + "\n"
    out = []
    if _on_triggers(text) != {"schedule", "workflow_dispatch"}:
        out.append(f"觸發器必須恰為 schedule＋workflow_dispatch，實際 {sorted(_on_triggers(text))}")
    cron_lines = re.findall(r"^\s*-?\s*cron:.*$", code, re.M)
    cron_vals = re.findall(r"^\s*-?\s*cron:\s*'([^']*)'\s*$", code, re.M)
    if len(cron_lines) != 1 or len(cron_vals) != 1:
        out.append(f"cron 必須恰一行（單引號字串），實際 {len(cron_lines)} 行")
    else:
        fields = cron_vals[0].split()
        if len(fields) != 5 or not (fields[0].isdigit() and fields[1].isdigit()):
            out.append(f"cron 的分與時必須是純整數：{cron_vals[0]!r}")
        else:
            if int(fields[0]) == 0:
                out.append("cron 分鐘不得為 0（避開整點壅塞）")
            if int(fields[1]) < 9:
                out.append("cron 時刻必須 ≥ UTC 09:00（台北 17:00 收盤後）")
    if not re.search(r"^      dry_run:[ \t]*\n(?:        .*\n)*?        default: 'true'[ \t]*$", code, re.M):
        out.append("手動 dispatch 的 dry_run input 預設值必須是 'true'")
    fetch = _step_block(text, _DAILY_FETCH_STEP)
    pending = _step_block(text, "Check for an unmerged data PR")
    publish = _step_block(text, "Publish via data PR")
    if fetch is None or pending is None or publish is None:
        return out + ["缺少取數／pending／發布步驟"]
    if _DAILY_DRY_RUN_ENV not in fetch:
        out.append("schedule 未被視為真跑（取數步驟的 DRY_RUN 必須在 schedule 時為 'false'）")
    if _step_if(fetch) != _DAILY_FETCH_IF:
        out.append("取數步驟條件必須恰為「手動 dry run，或 pending 閘 open == '0'」（schedule 不得繞過 pending 閘）")
    if _step_if(pending) != _DAILY_PENDING_IF:
        out.append("pending 檢查步驟條件必須恰為 schedule 或 dry_run == 'false'（真跑才查）")
    if _step_if(publish) != _DAILY_PUBLISH_IF:
        out.append("發布步驟條件必須恰為 !cancelled()＋（schedule 或 dry_run=='false'）＋pending 閘（dry run 不得發布）")
    if not re.search(r'ARGS="--dry-run"\n\s+if \[ "\$DRY_RUN" = "false" \]; then ARGS=""; fi', fetch):
        out.append("取數步驟必須預設 --dry-run，只有 DRY_RUN=false 才拿掉")
    # O-1342 (b)1：失敗不得當成功。整份每日 workflow（取數步驟、pending、發布步驟、job 層）都不得出現 `continue-on-error`（任何值，含 `false` 以外的表達式）。
    if re.search(r"continue-on-error", code):
        out.append("每日 workflow 不得使用 continue-on-error（取數／發布失敗必須讓 job 呈紅，不得當成成功）")
    return out


def daily_all_violations(name: str, text: str) -> list[str]:
    """對每日 workflow 的**全部**檢查（通用發布檢查＋G5 專屬＋G8 取數步驟）。"""
    return violations(name, text) + scheduled_daily_violations(text) + official_fetch_step_violations(text, fetch_step=_DAILY_FETCH_STEP)


@pytest.mark.parametrize("name", sorted(SCHEDULED_DAILY))
def test_scheduled_daily_workflow_ok(name):
    text = (WF / name).read_text(encoding="utf-8")
    assert name in CRONS and name not in DISPATCH_ONLY
    assert daily_all_violations(name, text) == []


def test_scheduled_daily_set_is_exactly_the_one_new_workflow_and_the_old_one_is_not_in_it():
    assert SCHEDULED_DAILY == frozenset({_DAILY_WF}) and "update_official_twse_cache.yml" not in SCHEDULED_DAILY
    assert SCHEDULED_DAILY.isdisjoint(DISPATCH_ONLY)
    for p in WF.glob("*.yml"):                       # 有 schedule 的檔，每一個都必須有對應的守衛（CRONS）——新 workflow 不得游離在守衛之外
        code = _code_lines(p.read_text(encoding="utf-8"))
        if re.search(r"^  schedule:", code, re.M) and "scripts/publish_data_pr.py" in code:
            assert p.name in CRONS, p.name


def _daily_text() -> str:
    return (WF / _DAILY_WF).read_text(encoding="utf-8")


def test_scheduled_daily_check_discriminates_the_other_workflows():
    """對照組：舊手動 workflow（無 schedule）與三支真 cron（觸發器／步驟名不同）不能被當成合規的每日 workflow（證明檢查不是恆綠）。"""
    for name in ("update_official_twse_cache.yml", "update_macro_history.yml", "update_sector_flow.yml", "update_macro_forward_test.yml"):
        assert scheduled_daily_violations((WF / name).read_text(encoding="utf-8")), name


@pytest.mark.parametrize("label,old,new", [
    ("second_cron", "    - cron: '23 9 * * 1-5'\n", "    - cron: '23 9 * * 1-5'\n    - cron: '41 10 * * 1-5'\n"),
    ("top_of_the_hour_minute", "'23 9 * * 1-5'", "'0 9 * * 1-5'"),
    ("before_utc_0900", "'23 9 * * 1-5'", "'23 8 * * 1-5'"),
    ("wildcard_hour", "'23 9 * * 1-5'", "'23 * * * 1-5'"),
    ("wildcard_minute", "'23 9 * * 1-5'", "'* 9 * * 1-5'"),
    ("cron_removed_leaving_schedule_key", "    - cron: '23 9 * * 1-5'\n", ""),
    ("extra_push_trigger", "on:\n  schedule:", "on:\n  push:\n  schedule:"),
    ("extra_pull_request_trigger", "on:\n  schedule:", "on:\n  pull_request:\n  schedule:"),
    ("dispatch_only_no_schedule", "  schedule:\n    - cron: '23 9 * * 1-5'\n", ""),
    ("dry_run_default_false", "default: 'true'", "default: 'false'"),
    ("schedule_not_treated_as_real_run", _DAILY_DRY_RUN_ENV, "DRY_RUN: ${{ github.event.inputs.dry_run }}"),
    ("fetch_step_runs_on_schedule_even_with_an_open_pr", _DAILY_FETCH_IF, "${{ github.event.inputs.dry_run != 'false' || steps.pending.outputs.open == '0' }}"),
    ("pending_gate_dropped_from_fetch", _DAILY_FETCH_IF, "${{ true }}"),
    ("pending_gate_dropped_from_publish", _DAILY_PUBLISH_IF,
     "${{ !cancelled() && (github.event_name == 'schedule' || github.event.inputs.dry_run == 'false') }}"),
    ("pending_step_skips_schedule", _DAILY_PENDING_IF, "${{ github.event.inputs.dry_run == 'false' }}"),
    ("publish_not_bound_to_dry_run", "(github.event_name == 'schedule' || github.event.inputs.dry_run == 'false')", "true"),
    ("publish_runs_on_dry_run_dispatch", _DAILY_PUBLISH_IF, "${{ !cancelled() && steps.pending.outputs.open == '0' }}"),
    ("default_dry_run_arg_removed", 'ARGS="--dry-run"', 'ARGS=""'),
    ("actions_write_permission", "    permissions:\n", "    permissions:\n      actions: write\n"),
    ("concurrency_cancels_in_progress", "cancel-in-progress: false", "cancel-in-progress: true"),
    ("concurrency_group_renamed", "group: data-publish-official-twse", "group: data-publish-official-twse-daily"),
    ("bare_git_push", "      - name: Publish via data PR", "      - run: git push\n      - name: Publish via data PR"),
    ("helper_removed", "scripts/publish_data_pr.py --job", "scripts/x.py --job"),
    ("fetch_step_gets_a_secret", "          DRY_RUN:", "          FINMIND_TOKEN: ${{ secrets.X }}\n          DRY_RUN:"),
    ("pending_step_removed_entirely", "      - name: Check for an unmerged data PR (real run only)", "      - name: Something else"),
    ("pending_step_stops_listing_prs", "gh pr list --state open --head auto/data-official-twse", "echo skip"),
    ("pending_id_removed", "        id: pending\n", ""),
])
def test_scheduled_daily_mutation_turns_red(label, old, new):
    text = _daily_text()
    assert text.count(old) >= 1, (label, "守衛測試的錨點已不存在")
    mutated = text.replace(old, new, 1)
    assert mutated != text
    assert daily_all_violations(_DAILY_WF, mutated), label


@pytest.mark.parametrize("label,old,new", [
    ("fetch_step_continue_on_error_true", "        id: update\n", "        id: update\n        continue-on-error: true\n"),
    ("fetch_step_continue_on_error_expression", "        id: update\n", "        id: update\n        continue-on-error: ${{ true }}\n"),
    ("job_level_continue_on_error", "    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    continue-on-error: true\n"),
    ("publish_step_continue_on_error", "      - name: Publish via data PR (no direct push to main)\n",
     "      - name: Publish via data PR (no direct push to main)\n        continue-on-error: true\n"),
    ("pending_step_continue_on_error", "        id: pending\n", "        id: pending\n        continue-on-error: true\n"),
])
def test_o1342_continue_on_error_anywhere_in_the_daily_workflow_turns_red(label, old, new):
    """O-1342 (b)1（W18）：取數步驟（以及整份每日 workflow）加 `continue-on-error` 會讓失敗被當成成功——必須被守衛擋下，且是 `scheduled_daily_violations` 自己擋（不是別條順便紅）。"""
    text = _daily_text()
    assert text.count(old) == 1, (label, "守衛測試的錨點已不存在")
    mutated = text.replace(old, new, 1)
    assert mutated != text
    assert any("continue-on-error" in v for v in scheduled_daily_violations(mutated)), label
    assert not any("continue-on-error" in v for v in scheduled_daily_violations(text))


def test_o1342_continue_on_error_check_ignores_comments_only():
    """註解裡提到 continue-on-error 不算（與本檔其他檢查同一個 `_code_lines` 規則）；真的 step 屬性才算。"""
    text = _daily_text()
    assert not any("continue-on-error" in v for v in scheduled_daily_violations("# continue-on-error 不得使用\n" + text))


def test_scheduled_daily_the_unmutated_file_is_clean_so_every_red_above_comes_from_its_mutation():
    assert daily_all_violations(_DAILY_WF, _daily_text()) == []


# ── G8：舊 workflow 的取數步驟檢查（`official_fetch_step_violations` 預設參數）一字未變；新 workflow 再套一次同樣的檢查 ──
def test_g8_the_old_workflow_fetch_step_check_is_unchanged_in_behavior():
    assert official_fetch_step_violations((WF / _OFFICIAL_WF).read_text(encoding="utf-8")) == []
    assert official_fetch_step_violations((WF / _OFFICIAL_WF).read_text(encoding="utf-8"), fetch_step=_DAILY_FETCH_STEP)         # 步驟名不同＝找不到＝紅


def test_g8_applying_the_fetch_step_check_to_the_daily_workflow_has_teeth():
    text = _daily_text()
    assert official_fetch_step_violations(text, fetch_step=_DAILY_FETCH_STEP) == []
    with_secret = text.replace("          DRY_RUN:", "          FINMIND_TOKEN: ${{ secrets.X }}\n          DRY_RUN:", 1)
    assert any("secrets." in v for v in official_fetch_step_violations(with_secret, fetch_step=_DAILY_FETCH_STEP))
    no_gate = text.replace("|| steps.pending.outputs.open == '0' }}", "}}", 1)
    assert any("pending" in v for v in official_fetch_step_violations(no_gate, fetch_step=_DAILY_FETCH_STEP))
    no_pending_step = text.replace("      - name: Check for an unmerged data PR (real run only)", "      - name: Other", 1)
    assert any("pending" in v for v in official_fetch_step_violations(no_pending_step, fetch_step=_DAILY_FETCH_STEP))
    # O-1342 (b)2：pending 閘查的分支名必須是精確的 auto/data-official-twse（加尾綴、換成別的分支都轉紅；舊檢查是子字串）
    for label, bad_head in (("suffix", "auto/data-official-twse-x"), ("other_branch", "auto/data-macro-history"), ("prefix_only", "auto/data-official")):
        mutated = text.replace("--head auto/data-official-twse --json", f"--head {bad_head} --json", 1)
        assert mutated != text, label
        assert any("pending" in v for v in official_fetch_step_violations(mutated, fetch_step=_DAILY_FETCH_STEP)), label
