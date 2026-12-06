"""STK-TWSE-PR2：`.github/workflows/merge_official_twse_data_pr.yml` 的靜態守衛（不依賴 yaml；與本 repo 其他 workflow 守衛同一種縮排 regex 風格）。

釘住：觸發精確、job 層最小權限（恰四項、不重複）、無 workflow 層 permissions、concurrency 精確、job `if` 精確（schedule＋success）、
不 checkout PR head、`workflow_run.*` 只經 env 傳入腳本且欄位白名單、無 PAT／其他 secrets、MERGE_LIVE 常數字面值（C1）、
不含會觸發既有守衛的字串。每項附負控（對文字做突變，檢查函式必須回報違規）。
"""
from __future__ import annotations

import re

import pytest

from tests._merge_official_twse_testkit import ROOT

WF = ROOT / ".github" / "workflows"
NAME = "merge_official_twse_data_pr.yml"
PUBLISHER_FILE = "publish_official_twse_daily.yml"

#: C1：合併後的第一個狀態。改成 'true' 的 1 行小 PR 必須同時改這個常數（並附 dry-run 證據，見 PR／#1199）。
EXPECTED_MERGE_LIVE = "false"

EXPECTED_IF = ("${{ (github.event_name == 'workflow_dispatch' && github.ref == 'refs/heads/main') || "
               "(github.event_name == 'workflow_run' && github.event.workflow_run.conclusion == 'success' && github.event.workflow_run.event == 'schedule' && "
               "github.event.workflow_run.head_repository.full_name == github.repository) }}")
EXPECTED_PERMISSIONS = [("actions", "write"), ("checks", "read"), ("pull-requests", "read"), ("contents", "write")]
WR_FIELDS_ALLOWED = {"name", "event", "conclusion", "path"}            # 傳進腳本 env 的欄位（嚴格）
WR_FIELDS_IN_IF = {"conclusion", "event", "head_repository"}            # job `if` 另用的欄位（R7：純防禦的非 fork 條件）
STEP_ENV_EXPECTED = {
    "GH_TOKEN": "${{ secrets.GITHUB_TOKEN }}",
    "EVENT_NAME": "${{ github.event_name }}",
    "DRY_RUN_INPUT": "${{ github.event.inputs.dry_run }}",
    "WR_NAME": "${{ github.event.workflow_run.name }}",
    "WR_EVENT": "${{ github.event.workflow_run.event }}",
    "WR_CONCLUSION": "${{ github.event.workflow_run.conclusion }}",
    "WR_PATH": "${{ github.event.workflow_run.path }}",
}
#: 這些字串出現在 merge 檔或其腳本會讓既有守衛轉紅（nopc／producer／freshness／vn1）。
GUARD_TRIP_TOKENS = ("fetch_endpoint", "pair_facts_and_ohlc", "TwseMarketDayResult", "OpenApiFetch", "parse_mi_5mins_hist", "result_from_fetch",
                     "MI_5MINS_HIST", "twse_openapi_client", "twse_market_day", "official_twse_freshness", "official_twse_mi5mins_cache_producer",
                     "environment", "--write", "risk-cap-writer", "risk_cap")
UNTRUSTED = ("pull_request_target", "head_ref", "head_branch", "display_title", "pull_request.", "event.pull_request", "head.ref", "head.sha", "head.label")


def code_of(text: str) -> str:
    """去掉整行註解與行尾註解（行尾 ` #` 之後）；本檔的 YAML 值內不含 ` #`。"""
    lines = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
    return "\n".join(re.sub(r"[ \t]#.*$", "", ln) for ln in lines) + "\n"


def on_keys(code: str) -> list[str]:
    m = re.search(r"^on:[ \t]*\n((?:(?:  .*)?\n)+)", code, re.M)
    return re.findall(r"^  ([A-Za-z_]+):", m.group(1), re.M) if m else []


def workflow_run_block(code: str) -> str:
    m = re.search(r"^  workflow_run:[ \t]*\n((?:    .*\n)+)", code, re.M)
    return m.group(1) if m else ""


def job_permissions(code: str) -> list[tuple[str, str]]:
    m = re.search(r"^    permissions:[ \t]*\n((?:      [A-Za-z-]+:[ \t]*\S+[ \t]*\n)+)", code, re.M)
    return re.findall(r"^      ([A-Za-z-]+):[ \t]*(\S+)", m.group(1), re.M) if m else []


def run_blocks(code: str) -> list[str]:
    out = []
    lines = code.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"^(\s*)(?:- )?run:[ \t]*(.*)$", ln)
        if not m:
            continue
        indent, rest = len(m.group(1)), m.group(2)
        if rest.strip() in ("|", "|-", ">", ">-"):
            body = []
            for nxt in lines[i + 1:]:
                if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                    break
                body.append(nxt)
            out.append("\n".join(body))
        else:
            out.append(rest)
    return out


def step_env(code: str) -> dict[str, str]:
    m = re.search(r"^      - name: Validate.*\n(?:        .*\n)*?        env:[ \t]*\n((?:          [A-Z_]+:.*\n)+)", code, re.M)
    return {k: v.strip() for k, v in re.findall(r"^          ([A-Z_]+):[ \t]*(.*)$", m.group(1), re.M)} if m else {}


def violations(text: str, *, publisher_text: str | None = None) -> list[str]:
    code = code_of(text)
    out: list[str] = []
    top = re.findall(r"^([A-Za-z_][\w-]*):", code, re.M)
    if top != ["name", "on", "concurrency", "jobs"]:
        out.append(f"頂層鍵必須恰為 name/on/concurrency/jobs（含：不得有 workflow 層 permissions／env），實際 {top}")
    if on_keys(code) != ["workflow_run", "workflow_dispatch"]:
        out.append(f"on 必須恰為 workflow_run＋workflow_dispatch，實際 {on_keys(code)}")
    wr = workflow_run_block(code)
    pub = publisher_text if publisher_text is not None else (WF / PUBLISHER_FILE).read_text(encoding="utf-8")
    pub_name = re.match(r"name:\s*(.+?)\s*$", pub.splitlines()[0]).group(1).strip("\"'")
    wf_list = re.findall(r"^    workflows:\s*\[(.*)\]\s*$", wr, re.M)
    if len(wf_list) != 1 or re.findall(r"""['"]([^'"]*)['"]""", wf_list[0]) != [pub_name]:
        out.append(f"workflow_run.workflows 必須恰為 publisher 的 name:（{pub_name!r}），實際 {wf_list}")
    if re.findall(r"^    types:\s*\[(.*)\]\s*$", wr, re.M) != ["completed"]:
        out.append("workflow_run.types 必須恰為 [completed]")
    if re.findall(r"^    branches:\s*\[(.*)\]\s*$", wr, re.M) != ["main"]:
        out.append("workflow_run.branches 必須恰為 [main]")
    if job_permissions(code) != EXPECTED_PERMISSIONS:
        out.append(f"job permissions 必須恰為 {EXPECTED_PERMISSIONS}（不得重複 key），實際 {job_permissions(code)}")
    if not re.search(r"^concurrency:[ \t]*\n  group: merge-official-twse-data-pr[ \t]*\n  cancel-in-progress: false[ \t]*\n", code, re.M):
        out.append("concurrency 必須恰為 group: merge-official-twse-data-pr＋cancel-in-progress: false")
    if re.findall(r"^    timeout-minutes:[ \t]*(\S+)", code, re.M) != ["110"]:
        out.append("timeout-minutes 必須為 110（D8）")
    ifs = re.findall(r"^    if:[ \t]*(.*?)[ \t]*$", text_without_comments(text), re.M)
    if ifs != [EXPECTED_IF]:
        out.append(f"job if 必須精確（schedule＋success；手動只准 main），實際 {ifs}")
    # MERGE_LIVE（C1）：只准在 job 層 env 出現一次，字面值固定
    if len(re.findall(r"MERGE_LIVE", code)) != 1 or not re.search(rf"^    env:[ \t]*\n      MERGE_LIVE: '{EXPECTED_MERGE_LIVE}'[ \t]*\n", code, re.M):
        out.append(f"MERGE_LIVE 必須只在 job 層 env 出現一次且字面值為 '{EXPECTED_MERGE_LIVE}'")
    # steps
    uses = re.findall(r"^\s*(?:- )?uses:[ \t]*(\S+)", code, re.M)
    if uses != ["actions/checkout@v4"]:
        out.append(f"只准 actions/checkout@v4（不下載 artifact、不用第三方 action），實際 {uses}")
    if not re.search(r"uses: actions/checkout@v4[ \t]*\n        with:[ \t]*\n          persist-credentials: false[ \t]*\n", code):
        out.append("checkout 必須 persist-credentials: false")
    if re.search(r"^\s*(ref|repository|token):", code, re.M):
        out.append("checkout 不得指定 ref／repository／token（只取預設分支的腳本，不 checkout PR head）")
    runs = run_blocks(code)
    if runs != ["python3 scripts/merge_official_twse_data_pr.py"]:
        out.append(f"唯一的 run 必須是 python3 scripts/merge_official_twse_data_pr.py，實際 {runs}")
    if any("${{" in r for r in runs):
        out.append("run 內不得內插 ${{ }} 表達式（workflow_run.* 只經 env 傳入）")
    if step_env(code) != STEP_ENV_EXPECTED:
        out.append(f"步驟 env 必須恰為 {sorted(STEP_ENV_EXPECTED)}，實際 {step_env(code)}")
    fields = set(re.findall(r"github\.event\.workflow_run\.([A-Za-z_]+)", code))
    if fields != WR_FIELDS_ALLOWED | WR_FIELDS_IN_IF:
        out.append(f"workflow_run.* 欄位必須恰為 {sorted(WR_FIELDS_ALLOWED | WR_FIELDS_IN_IF)}，實際 {sorted(fields)}")
    env_fields = set(re.findall(r"github\.event\.workflow_run\.([A-Za-z_]+)", "\n".join(step_env(code).values())))
    if env_fields != WR_FIELDS_ALLOWED:
        out.append(f"傳進腳本 env 的 workflow_run.* 欄位必須恰為 {sorted(WR_FIELDS_ALLOWED)}，實際 {sorted(env_fields)}")
    if re.findall(r"^        default:[ \t]*(.*?)[ \t]*$", code, re.M) != ["'true'"]:
        out.append("workflow_dispatch 的 dry_run 輸入 default 必須是 'true'")
    if re.findall(r"^    runs-on:[ \t]*(.*?)[ \t]*$", code, re.M) != ["ubuntu-latest"]:
        out.append("runs-on 必須恰為 ubuntu-latest（不得 self-hosted）")
    job_env = re.search(r"^    env:[ \t]*\n((?:      [A-Za-z_]+:.*\n)+)", code, re.M)
    if not job_env or re.findall(r"^      ([A-Za-z_]+):", job_env.group(1), re.M) != ["MERGE_LIVE"]:
        out.append("job 層 env 必須只有 MERGE_LIVE 一個鍵")
    if set(re.findall(r"secrets\.([A-Za-z_]+)", code)) != {"GITHUB_TOKEN"}:
        out.append("只准 secrets.GITHUB_TOKEN（不得有 PAT 或其他 secrets）")
    if re.search(r"(?i)\bPAT\b|personal[_ -]?access|GH_PAT|\bapp[_-]?id\b|private[_-]?key", code):
        out.append("不得出現 PAT／GitHub App 金鑰字樣")
    for tok in UNTRUSTED:
        if tok in code:
            out.append(f"不得出現不可信上下文／pull_request_target：{tok}")
    for tok in GUARD_TRIP_TOKENS:
        if tok in text:
            out.append(f"含會觸發既有守衛的字串：{tok}")
    if "write-all" in code or re.search(r"^permissions:", code, re.M):
        out.append("不得有 write-all／workflow 層 permissions")
    return out


def text_without_comments(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


@pytest.fixture(scope="module")
def text() -> str:
    return (WF / NAME).read_text(encoding="utf-8")


def test_the_workflow_file_exists_and_is_clean(text):
    assert violations(text) == []


def test_script_env_names_are_all_provided_by_the_workflow(text):
    script = (ROOT / "scripts" / "merge_official_twse_data_pr.py").read_text(encoding="utf-8")
    read = set(re.findall(r'env(?:\.get\(|\[)\s*"([A-Z_]+)"', script))
    provided = set(step_env(code_of(text))) | {"GITHUB_REPOSITORY", "MERGE_LIVE", "GITHUB_STEP_SUMMARY"}
    assert read <= provided, read - provided
    assert {"EVENT_NAME", "DRY_RUN_INPUT", "WR_NAME", "WR_EVENT", "WR_CONCLUSION", "WR_PATH", "MERGE_LIVE", "GITHUB_REPOSITORY"} <= read


def test_merge_live_is_currently_false_c1(text):
    """C1：合併後所有觸發路徑一律 dry-run。把它改成 'true' 必須是另一個 1 行小 PR（同時改本檔的 EXPECTED_MERGE_LIVE）。"""
    assert EXPECTED_MERGE_LIVE == "false"
    assert re.findall(r"^      MERGE_LIVE: '([a-z]+)'[ \t]*$", code_of(text), re.M) == ["false"]


def test_workflow_name_is_distinct_and_the_file_is_the_only_one_with_this_name():
    names = {p.name: re.match(r"name:\s*(.+)", p.read_text(encoding="utf-8")).group(1) for p in WF.glob("*.yml")}
    mine = names[NAME]
    assert [n for n, v in names.items() if v == mine] == [NAME]


# ─────────────────────────── 負控：突變必須被抓到 ───────────────────────────
def _replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


MUTATIONS = {
    "extra trigger schedule": lambda t: _replace_once(t, "  workflow_dispatch:\n", "  schedule:\n    - cron: '0 0 * * *'\n  workflow_dispatch:\n"),
    "extra trigger pull_request": lambda t: _replace_once(t, "  workflow_dispatch:\n", "  pull_request:\n  workflow_dispatch:\n"),
    "pull_request_target": lambda t: _replace_once(t, "  workflow_dispatch:\n", "  pull_request_target:\n  workflow_dispatch:\n"),
    "workflow name drift": lambda t: _replace_once(t, "Publish Official TWSE Daily (11672 FMTQIK + 11755)", "Publish Official TWSE Daily"),
    "extra workflows entry": lambda t: _replace_once(t, 'workflows: ["Publish Official TWSE Daily (11672 FMTQIK + 11755)"]', 'workflows: ["Publish Official TWSE Daily (11672 FMTQIK + 11755)", "PR Check（pytest fast + AppTest slow）"]'),
    "types widened": lambda t: _replace_once(t, "types: [completed]", "types: [completed, requested]"),
    "branches dropped": lambda t: _replace_once(t, "    branches: [main]\n", ""),
    "branches widened": lambda t: _replace_once(t, "branches: [main]", "branches: [main, dev]"),
    "permission added": lambda t: _replace_once(t, "      contents: write", "      contents: write\n      pull-requests: write"),
    "permission duplicated actions": lambda t: _replace_once(t, "      checks: read", "      actions: write\n      checks: read"),
    "permission widened": lambda t: _replace_once(t, "      checks: read", "      checks: write"),
    "permission removed": lambda t: _replace_once(t, "      checks: read           # commits/{sha}/check-runs 交叉驗證\n", ""),
    "workflow-level permissions": lambda t: _replace_once(t, "concurrency:\n", "permissions: write-all\n\nconcurrency:\n"),
    "write-all": lambda t: _replace_once(t, "      contents: write ", "      contents: write-all "),
    "concurrency cancel": lambda t: _replace_once(t, "cancel-in-progress: false", "cancel-in-progress: true"),
    "concurrency group": lambda t: _replace_once(t, "group: merge-official-twse-data-pr", "group: other"),
    "timeout": lambda t: _replace_once(t, "timeout-minutes: 110", "timeout-minutes: 360"),
    "if drops success": lambda t: _replace_once(t, " && github.event.workflow_run.conclusion == 'success'", ""),
    "if drops schedule": lambda t: _replace_once(t, " && github.event.workflow_run.event == 'schedule'", ""),
    "if drops main-only dispatch": lambda t: _replace_once(t, " && github.ref == 'refs/heads/main'", ""),
    "if drops fork guard (R7)": lambda t: _replace_once(t, " && github.event.workflow_run.head_repository.full_name == github.repository", ""),
    "if fork guard inverted (R7)": lambda t: _replace_once(t, "head_repository.full_name == github.repository", "head_repository.full_name != github.repository"),
    "runs-on self-hosted (R6)": lambda t: _replace_once(t, "runs-on: ubuntu-latest", "runs-on: self-hosted"),
    "runs-on list (R6)": lambda t: _replace_once(t, "runs-on: ubuntu-latest", "runs-on: [self-hosted, linux]"),
    "job env extra key (R6)": lambda t: _replace_once(t, "      MERGE_LIVE: 'false'\n", "      MERGE_LIVE: 'false'\n      EXTRA_FLAG: 'x'\n"),
    "job env extra key before (R6)": lambda t: _replace_once(t, "      MERGE_LIVE: 'false'\n", "      GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}\n      MERGE_LIVE: 'false'\n"),
    "dry_run default false (R6)": lambda t: _replace_once(t, "        default: 'true'", "        default: 'false'"),
    "merge live true": lambda t: _replace_once(t, "MERGE_LIVE: 'false'", "MERGE_LIVE: 'true'"),
    "merge live unquoted": lambda t: _replace_once(t, "MERGE_LIVE: 'false'", "MERGE_LIVE: false"),
    "merge live moved to step env": lambda t: _replace_once(t, "          WR_PATH: ${{ github.event.workflow_run.path }}\n", "          WR_PATH: ${{ github.event.workflow_run.path }}\n          MERGE_LIVE: 'false'\n"),
    "checkout PR head": lambda t: _replace_once(t, "          persist-credentials: false\n", "          persist-credentials: false\n          ref: ${{ github.event.pull_request.head.sha }}\n"),
    "checkout persists credentials": lambda t: _replace_once(t, "persist-credentials: false", "persist-credentials: true"),
    "checkout with token": lambda t: _replace_once(t, "          persist-credentials: false\n", "          persist-credentials: false\n          token: ${{ secrets.GITHUB_TOKEN }}\n"),
    "download artifact": lambda t: t + "      - uses: actions/download-artifact@v4\n",
    "third-party action": lambda t: t + "      - uses: someone/action@v1\n",
    "inline expression in run": lambda t: _replace_once(t, "run: python3 scripts/merge_official_twse_data_pr.py", "run: python3 scripts/merge_official_twse_data_pr.py ${{ github.event.workflow_run.name }}"),
    "extra run step": lambda t: t + "      - run: echo hi\n",
    "unlisted workflow_run field": lambda t: _replace_once(t, "          WR_PATH:", "          WR_BRANCH: ${{ github.event.workflow_run.head_branch }}\n          WR_PATH:"),
    "display_title": lambda t: _replace_once(t, "          WR_PATH:", "          WR_TITLE: ${{ github.event.workflow_run.display_title }}\n          WR_PATH:"),
    "PAT secret": lambda t: _replace_once(t, "GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}", "GH_TOKEN: ${{ secrets.MY_PAT }}"),
    "extra secret": lambda t: _replace_once(t, "          WR_PATH:", "          X: ${{ secrets.OTHER }}\n          WR_PATH:"),
    "guard-trip token": lambda t: t + "# MI_5MINS_HIST\n",
    "environment key": lambda t: _replace_once(t, "    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    environment: production\n"),
    "workflow-level env": lambda t: _replace_once(t, "concurrency:\n", "env:\n  X: '1'\n\nconcurrency:\n"),
}


@pytest.mark.parametrize("label", sorted(MUTATIONS))
def test_negative_control_every_mutation_is_caught(text, label):
    mutated = MUTATIONS[label](text)
    assert mutated != text
    assert violations(mutated), label


def test_negative_control_publisher_rename_breaks_the_binding(text):
    pub = (WF / PUBLISHER_FILE).read_text(encoding="utf-8")
    renamed = pub.replace(pub.splitlines()[0], "name: Renamed Publisher", 1)
    assert violations(text, publisher_text=renamed)
    assert violations(text, publisher_text=pub) == []


def test_negative_control_comments_do_not_hide_or_fake_anything(text):
    assert violations(text) == []
    # 註解裡出現不可信字樣不算違規（只看程式碼行）；但把它放進程式碼行就算
    assert violations(text + "# pull_request_target\n") == []
    assert violations(text + "      - run: echo ${{ github.head_ref }}\n")
