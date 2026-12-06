"""STK-TWSE-PR2（O 建議 4／AI2 條件 C3）：workflow「能力白名單」——全 repo 收緊，不放寬任何既有守衛。

背景：既有守衛只檢查「已登記在 CRONS 的 workflow」；一個「未入 CRONS、手動、帶 actions: write＋發布 helper＋merge PUT」的第三個 workflow
在 PR2 之前 0 個守衛擋得住。本檔補上三條（對所有 .github/workflows/*.yml，去掉註解後判定）：
  T1  任何 workflow 呼叫 `scripts/publish_data_pr.py` ⇒ 必須在 `CRONS`（才會受通用發布檢查）。
  T2  任何 workflow 含 `actions: write`／`gh workflow`／`/dispatches`／`/merge`／`gh pr merge`／`merge_method` ⇒ 必須恰為 `merge_official_twse_data_pr.yml`。
  T3  `workflow_run` 觸發只准該檔；`pull_request_target` 全 repo 禁用。
另：任何寫 `data_cache/official` 的 workflow 必須屬既有的 `OFFICIAL_PATH_PAIR`（merge 檔不寫資料、不在其中；它不含該路徑字面值）。
純函式 `capability_violations({檔名: 內文})` 供負控以合成 workflow 文字餵入。
"""
from __future__ import annotations

import re

import pytest

from tests.test_cron_workflows_no_direct_push import CRONS, OFFICIAL_PATH_PAIR, WF

MERGE_WORKFLOW = "merge_official_twse_data_pr.yml"
PUBLISH_HELPER = "scripts/publish_data_pr.py"
T2_PATTERNS = (
    r"\bactions:\s*write\b",
    r"\bgh\s+workflow\b",
    r"/dispatches\b",
    r"/merge\b",
    r"\bgh\s+pr\s+merge\b",
    r"\bmerge_method\b",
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
        if re.search(r"^  workflow_run:", code, re.M) and name != MERGE_WORKFLOW:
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
