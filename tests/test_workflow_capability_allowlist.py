"""STK-TWSE-PR2（O 建議 4／AI2 條件 C3）：workflow「能力白名單」——全 repo 收緊，不放寬任何既有守衛。

背景：既有守衛只檢查「已登記在 CRONS 的 workflow」；一個「未入 CRONS、手動、帶 actions: write＋發布 helper＋merge PUT」的第三個 workflow
在 PR2 之前 0 個守衛擋得住。本檔補上三條（對所有 .github/workflows/*.yml，去掉註解後判定）：
  T1  任何 workflow 碼中出現 `publish_data_pr`（子字串；含 `-m scripts.publish_data_pr`、runpy）⇒ 必須在 `CRONS`（才會受通用發布檢查）。
  T2  任何 workflow 含 `actions: write`／`write-all`／`gh workflow`／`/dispatches`／`/merge`／`gh pr merge`／`merge_method`／`mergePullRequest`／
      `enablePullRequestAutoMerge`／`automerge`（不分大小寫）⇒ 必須恰為 `merge_official_twse_data_pr.yml`。
  T3  `workflow_run` 只准該檔（任何寫法；`\bworkflow_run\b` 全字比對）；`pull_request_target` 全 repo 禁用。
另：任何寫 `data_cache/official` 的 workflow 必須屬既有的 `OFFICIAL_PATH_PAIR`（merge 檔不寫資料、不在其中；它不含該路徑字面值）。
純函式 `capability_violations({檔名: 內文})` 供負控以合成 workflow 文字餵入。
"""
from __future__ import annotations

import re

import pytest

from tests.test_cron_workflows_no_direct_push import CRONS, OFFICIAL_PATH_PAIR, WF

MERGE_WORKFLOW = "merge_official_twse_data_pr.yml"
PUBLISH_HELPER = "publish_data_pr"        # 子字串比對：涵蓋 scripts/publish_data_pr.py、python -m scripts.publish_data_pr、runpy、cd scripts && …
T2_PATTERNS = (
    r"\bactions:\s*write\b",
    r"\bgh\s+workflow\b",
    r"/dispatches\b",
    r"/merge\b",
    r"\bgh\s+pr\s+merge\b",
    r"\bmerge_method\b",
    r"\bwrite-all\b",                 # 任何層級的 permissions: write-all
    r"mergePullRequest",               # GraphQL 合併
    r"enablePullRequestAutoMerge",     # GraphQL 啟用 auto-merge
    r"(?i)automerge",                  # 第三方 automerge action／腳本
)


def _code(text: str) -> str:
    """去整行註解與行尾註解（行尾註解常提到 `actions: write` 這類字樣）。"""
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    return "\n".join(re.sub(r"[ \t]#.*$", "", ln) for ln in lines) + "\n"


def capability_violations(workflows: dict[str, str]) -> list[str]:
    out: list[str] = []
    for name, text in sorted(workflows.items()):
        code = _code(text)
        if PUBLISH_HELPER in code and name not in CRONS:
            out.append(f"T1 {name}: 呼叫 {PUBLISH_HELPER} 但不在 CRONS")
        for pat in T2_PATTERNS:
            if re.search(pat, code) and name != MERGE_WORKFLOW:
                out.append(f"T2 {name}: 含合併／dispatch 能力 {pat!r}，只有 {MERGE_WORKFLOW} 可以")
        if re.search(r"\bworkflow_run\b", code) and name != MERGE_WORKFLOW:       # 任何寫法（block／flow／quoted／深縮排）一律違規
            out.append(f"T3 {name}: workflow_run 觸發只准 {MERGE_WORKFLOW}")
        if re.search(r"\bpull_request_target\b", code):
            out.append(f"T3 {name}: pull_request_target 全 repo 禁用")
        if "data_cache/official" in code and name not in OFFICIAL_PATH_PAIR:
            out.append(f"PATH {name}: 寫／碰 data_cache/official 的 workflow 必須屬 OFFICIAL_PATH_PAIR")
    return out


def real_workflows() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(WF.glob("*.yml"))}


def test_every_real_workflow_satisfies_the_capability_allowlist():
    assert capability_violations(real_workflows()) == []


def test_the_allowlist_is_not_vacuous_on_the_real_repo():
    """空轉防線：真的有該 merge workflow、它真的帶有 T2 能力與 workflow_run、其餘 workflow 真的存在且被掃到。"""
    wfs = real_workflows()
    assert MERGE_WORKFLOW in wfs and len(wfs) >= 10
    code = _code(wfs[MERGE_WORKFLOW])
    assert re.search(r"\bactions:\s*write\b", code) and re.search(r"^  workflow_run:", code, re.M)
    # merge 檔本身若被當成「別的檔名」就必須違規（證明 T2/T3 對它有牙齒）
    renamed = {("renamed_" + n if n == MERGE_WORKFLOW else n): t for n, t in wfs.items()}
    v = capability_violations(renamed)
    assert any(x.startswith("T2") for x in v) and any(x.startswith("T3") for x in v)


def test_the_set_of_workflows_holding_merge_or_dispatch_capability_is_exactly_the_merge_workflow():
    holders = {n for n, t in real_workflows().items() if any(re.search(p, _code(t)) for p in T2_PATTERNS)}
    assert holders == set() or holders == {MERGE_WORKFLOW}
    assert MERGE_WORKFLOW in {n for n, t in real_workflows().items() if re.search(T2_PATTERNS[0], _code(t))}


def test_helper_callers_are_exactly_the_registered_crons():
    callers = {n for n, t in real_workflows().items() if PUBLISH_HELPER in _code(t)}
    assert callers == set(CRONS)


# ─────────────────────────── 負控（合成 workflow 文字） ───────────────────────────
BASE = {n: t for n, t in real_workflows().items()}

THIRD_MANUAL = """name: Third manual publisher
on:
  workflow_dispatch:
jobs:
  j:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      actions: write
    steps:
      - run: python scripts/publish_data_pr.py --job x --paths data_cache/official/ --commit-msg m
      - run: gh api -X PUT /repos/o/r/pulls/1/merge -f merge_method=squash
"""


def _with(name: str, text: str) -> dict[str, str]:
    d = dict(BASE)
    d[name] = text
    return d


def test_negative_control_third_manual_workflow_with_helper_and_merge_is_caught():
    v = capability_violations(_with("third.yml", THIRD_MANUAL))
    assert any(x.startswith("T1") for x in v)                         # 有 helper 但不在 CRONS
    assert any(x.startswith("T2") for x in v)                         # actions: write／/merge／merge_method
    assert any(x.startswith("PATH") for x in v)                       # 寫 data_cache/official 但不在成對名單


@pytest.mark.parametrize("snippet,tag", [
    ("      actions: write\n", "T2"),
    ("      - run: gh workflow run pr-check.yml --ref x\n", "T2"),
    ("      - run: gh api -X POST /repos/o/r/actions/workflows/x/dispatches\n", "T2"),
    ("      - run: gh pr merge 1 --squash\n", "T2"),
    ("      - run: curl -X PUT .../pulls/1/merge\n", "T2"),
    ("      - run: echo merge_method=squash\n", "T2"),
])
def test_negative_control_each_capability_added_to_an_existing_workflow_is_caught(snippet, tag):
    name = "update_sector_flow.yml"
    mutated = BASE[name].rstrip("\n") + "\n" + snippet
    v = capability_violations(_with(name, mutated))
    assert any(x.startswith(tag) and name in x for x in v), v


def test_negative_control_workflow_run_trigger_in_another_file_is_caught():
    name = "update_sector_flow.yml"
    text = BASE[name].replace("\non:\n", "\non:\n  workflow_run:\n    workflows: [x]\n    types: [completed]\n", 1)
    assert text != BASE[name]
    assert any(x.startswith("T3") and name in x for x in capability_violations(_with(name, text)))


def test_negative_control_pull_request_target_anywhere_is_caught():
    name = "pr-check.yml"
    text = BASE[name].replace("\non:\n", "\non:\n  pull_request_target:\n", 1)
    assert text != BASE[name]
    assert any(x.startswith("T3") and "pull_request_target" in x for x in capability_violations(_with(name, text)))
    # 連 merge 檔本身也不准
    mt = BASE[MERGE_WORKFLOW].replace("\non:\n", "\non:\n  pull_request_target:\n", 1)
    assert any("pull_request_target" in x for x in capability_violations(_with(MERGE_WORKFLOW, mt)))


def test_negative_control_helper_caller_missing_from_crons_is_caught():
    name = "update_sector_flow.yml"
    renamed = {("zz_" + n if n == name else n): t for n, t in BASE.items()}
    assert any(x.startswith("T1") for x in capability_violations(renamed))


def test_negative_control_merge_workflow_renamed_is_caught():
    renamed = {("merge_official_twse_data_pr2.yml" if n == MERGE_WORKFLOW else n): t for n, t in BASE.items()}
    v = capability_violations(renamed)
    assert any(x.startswith("T2") for x in v) and any(x.startswith("T3") for x in v)


def test_negative_control_writing_official_data_from_a_new_workflow_is_caught():
    text = "name: x\non:\n  workflow_dispatch:\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: git add data_cache/official/\n"
    assert any(x.startswith("PATH") for x in capability_violations(_with("evil.yml", text)))


def test_comments_alone_never_trip_or_hide_the_checks():
    name = "update_sector_flow.yml"
    assert capability_violations(_with(name, BASE[name] + "# actions: write gh workflow /dispatches /merge pull_request_target\n")) == []


# ─────────────────────────── 修正輪 MF-2：旁路樣本（O1 QA #1199 c7452123644） ───────────────────────────
#: O 的旁路：flow 式 `on:`＋`workflow_run`＋`permissions: write-all`（舊版 T2 只認字面 `actions: write`、T3 只認行首 `  workflow_run:`）。
O_BYPASS = """name: bypass
on: {workflow_run: {workflows: [x], types: [completed]}}
permissions: write-all
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""

BYPASS_SAMPLES = {
    "T3 O's flow-style on + workflow_run": (O_BYPASS, ("T3", "T2")),
    "T3 flow list": ("name: b\non: [workflow_run, push]\njobs: {}\n", ("T3",)),
    "T3 flow mapping inline": ("name: b\non: {workflow_run: {}}\njobs: {}\n", ("T3",)),
    "T3 nested deeper indent": ("name: b\non:\n    workflow_run:\n      types: [completed]\njobs: {}\n", ("T3",)),
    "T3 quoted key": ("name: b\non:\n  'workflow_run':\n    types: [completed]\njobs: {}\n", ("T3",)),
    "T2 write-all": ("name: b\non: push\npermissions: write-all\njobs: {}\n", ("T2",)),
    "T2 write-all in job permissions": ("name: b\non: push\njobs:\n  j:\n    permissions: write-all\n    runs-on: x\n    steps: []\n", ("T2",)),
    "T2 graphql mergePullRequest": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'\n", ("T2",)),
    "T2 graphql enablePullRequestAutoMerge": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {}) { clientMutationId } }'\n", ("T2",)),
    "T2 third-party automerge action": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - uses: pascalgn/automerge-action@v0.16.4\n", ("T2",)),
    "T2 AutoMerge casing": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - uses: someone/AutoMerge@v1\n", ("T2",)),
    "T1 python -m scripts.publish_data_pr": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: python -m scripts.publish_data_pr --job x --paths y --commit-msg m\n", ("T1",)),
    "T1 runpy": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: python -c \"import runpy; runpy.run_module('scripts.publish_data_pr', run_name='__main__')\"\n", ("T1",)),
    "T1 runpy run_path": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: python -c \"import runpy; runpy.run_path('scripts/publish_data_pr.py')\"\n", ("T1",)),
    "T1 relative cd": ("name: b\non: push\njobs:\n  j:\n    runs-on: x\n    steps:\n      - run: cd scripts && python publish_data_pr.py --job x\n", ("T1",)),
}


@pytest.mark.parametrize("label", sorted(BYPASS_SAMPLES))
def test_mf2_every_bypass_sample_is_caught_by_the_intended_check(label):
    text, tags = BYPASS_SAMPLES[label]
    v = capability_violations(_with("evil.yml", text))
    for tag in tags:
        assert any(x.startswith(tag) and "evil.yml" in x for x in v), (label, tag, v)


def test_mf2_the_same_samples_are_clean_when_placed_in_comments_only():
    for label, (text, _) in BYPASS_SAMPLES.items():
        commented = "\n".join("# " + ln for ln in text.splitlines()) + "\n"
        assert capability_violations(_with("evil.yml", commented)) == [], label


def test_mf2_os_bypass_is_red_and_the_merge_workflow_itself_is_still_allowed():
    assert capability_violations(_with("evil.yml", O_BYPASS))
    assert capability_violations(BASE) == []


def test_mf2_workflow_run_in_the_merge_workflow_is_the_only_allowed_one():
    renamed = {("zz_" + n if n == MERGE_WORKFLOW else n): t for n, t in BASE.items()}
    assert any(x.startswith("T3") for x in capability_violations(renamed))
    for n, t in BASE.items():
        if n != MERGE_WORKFLOW:
            assert not re.search(r"\bworkflow_run\b", _code(t)), n


def test_mf2_scan_of_every_existing_workflow_has_no_false_positive():
    """修後對 repo 全部現有 workflow 掃描：新 regex 不得誤紅（若誤判，須回報而不是放寬）。"""
    wfs = real_workflows()
    assert len(wfs) >= 10 and capability_violations(wfs) == []
    for n, t in wfs.items():
        c = _code(t)
        for pat in (r"\bwrite-all\b", r"mergePullRequest", r"enablePullRequestAutoMerge", r"(?i)automerge", r"\bworkflow_run\b"):
            assert (n == MERGE_WORKFLOW and pat == r"\bworkflow_run\b") or not re.search(pat, c), (n, pat)
        assert ("publish_data_pr" in c) == (n in CRONS), n
