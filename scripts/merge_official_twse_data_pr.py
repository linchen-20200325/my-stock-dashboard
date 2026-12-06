#!/usr/bin/env python3
"""STK-TWSE-PR2：每日官方 TWSE 資料 PR 的「窄範圍自動合併」腳本（純 stdlib＋`gh` CLI；不 import 專案任何模組）。

授權脈絡（原文見 docs/DECISIONS.md DEC-231）：客戶裁示「只有每日證交所資料 PR、改動只限 data_cache/official/、CI 全綠時自動合併；
程式碼與其他資料仍走原本驗收」。本檔只服務這一個窄例外；其餘 PR 一律不碰。

流程（任一步不成立＝停止、不合併、不重試；只記錄 status＋message）：
  1. 入口驗證：觸發來源必須是「每日 publisher 的排程 run 且 conclusion=success」，或手動 dispatch。
  2. 找唯一 open PR：head 恰為 BRANCH、base=main、head repo＝本 repo（非 fork）、author＝github-actions[bot]（Bot）、非 Draft。
  3. files API（完整分頁）：1 ≤ 檔數 ≤ MAX_FILES 且＝PR 的 changed_files；status 只 added／modified、無 previous_filename；每檔過 `path_ok`。
  4. PR 內所有 commit 的 author／committer 必為 github-actions[bot]；每檔在 head SHA 上必須是合法 JSON 且不超過 MAX_FILE_BYTES。
  5. 若落後 main：至多 1 次 update-branch（帶 expected_head_sha；衝突即停；只在 live 才做），更新後對新 head 全部重驗。
  6. dispatch `pr-check.yml`（ref＝BRANCH）；以「dispatch 前後 run 集合恰新增 1 筆」識別 run，驗 head_sha／event／path／run_attempt；輪詢到完成。
  7. 五項 job 各恰一筆且 conclusion 嚴格 success（skipped／neutral／cancelled 一律不合併）＋ `commits/{H}/check-runs` 交叉驗證（app id、check_suite）。
  8. 合併前重驗 PR／files／commits／base／head 全不變。
  9. 只有 MERGE_LIVE=='true' 且非 dry run 才 `PUT /pulls/{n}/merge`（sha＝已驗證的 head、squash、固定 title／message）；否則只記錄「would merge」。
 10. 合併成功後 dispatch 一次 main 的 pr-check（資訊性、不當 Gate）。

⚠️ 本檔不使用 PAT；只用 workflow 提供的 GITHUB_TOKEN（環境變數 GH_TOKEN）。零重試、零 sleep 以外的節流。
⚠️ 「merge workflow 生效」本身屬程式變更，須走 PR＋非作者 QA＋同 head CI＋branch protection（DEC-231）。
"""
from __future__ import annotations

import base64
import binascii
import datetime
import json
import os
import re
import subprocess
import sys
import time
from typing import Any
from urllib.parse import quote

# ───────────────────────────── 常數（與 workflow／publisher／pr-check 的一致性由 tests 釘死） ─────────────────────────────
BRANCH = "auto/data-official-twse"                     # = publisher 的 `--head`／helper 的 auto/data-<job>
BASE_BRANCH = "main"
BOT_LOGIN = "github-actions[bot]"
BOT_NAME = BOT_LOGIN                                    # = scripts/publish_data_pr.py::BOT_NAME
BOT_EMAIL_HELPER = "github-actions[bot]@users.noreply.github.com"            # = scripts/publish_data_pr.py::BOT_EMAIL
BOT_EMAIL_NUMERIC = "41898282+github-actions[bot]@users.noreply.github.com"   # GitHub 對 Actions bot 的標準 noreply 位址
BOT_EMAILS = (BOT_EMAIL_HELPER, BOT_EMAIL_NUMERIC)
WEB_FLOW_LOGIN = "web-flow"                             # GitHub 自己代為建立的 merge commit（update-branch）的 committer

PATH_PREFIX = "data_cache/official/"                   # = publisher 的 `--paths`
FILENAME_RE = re.compile(r"twse_(fmtqik|mi5mins)(\.(body|attempts)|\.snapshot\.([0-9]{4}-[0-9]{2}-[0-9]{2})\.body)?\.json", re.ASCII)
MAX_FILES = 16
#: D10：單檔大小上限。依據：main 上 data_cache/official/ 目前只有人工維護的 NOTICE.md，尚無任何資料檔可供「現檔大小×10」推算；
#: 官方兩端點單次回應是當月窗口（約 20–25 列、數 KB），帳本為 append-only（每日約百位元組）。故取保守常數 512 KiB
#: （低於 contents API 的 1 MiB 上限；遠高於任何預期值、遠低於可疑量）。⚠️ 待首批真實資料入 main 後依「現檔×10」覆核（見 PR 描述）。
MAX_FILE_BYTES = 524288

PUBLISHER_NAME = "Publish Official TWSE Daily (11672 FMTQIK + 11755)"
PUBLISHER_PATHS = (".github/workflows/publish_official_twse_daily.yml",
                   ".github/workflows/publish_official_twse_daily.yml@main",
                   ".github/workflows/publish_official_twse_daily.yml@refs/heads/main")
PR_CHECK_WORKFLOW = "pr-check.yml"
PR_CHECK_PATH = ".github/workflows/pr-check.yml"
GITHUB_ACTIONS_APP_ID = 15368
REQUIRED_CHECKS = (
    "Fast checks (pytest unit, ~30s)",
    "Slow tests (AppTest, informational)",
    "ui2-browser (streamlit 1.56.0)",
    "ui2-browser (streamlit 1.59.2)",
    "ui2-browser-gate",
)

POLL_INTERVAL_S = 30
CI_TIMEOUT_S = 45 * 60                                  # D8：單輪輪詢 ≤45 分
DISPATCH_FIND_TRIES = 12
DISPATCH_FIND_INTERVAL_S = 10
UPDATE_WAIT_TRIES = 12
UPDATE_WAIT_INTERVAL_S = 5
MAX_UPDATE_BRANCH = 1                                   # D3：至多 1 次

MERGE_METHOD = "squash"
MERGE_TITLE = "官方 TWSE 每日資料（merge workflow 依 DEC-231 窄範圍合併）"
MERGE_MESSAGE = "僅限 data_cache/official/；同 head CI 全綠、白名單檔案、sha 綁定；依 DEC-231 窄範圍自動合併。"
SUMMARY_NOTE = "由 merge workflow 依 DEC-231 窄範圍合併"

_SHA_RE = re.compile(r"[0-9a-f]{40}")
_REPO_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")


# ───────────────────────────── 例外與 gh 介面 ─────────────────────────────
class GhError(Exception):
    """`gh api` 非 2xx／逾時。只帶 status＋message（不重試）。"""

    def __init__(self, status: int | None, message: str):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message


class Stop(Exception):
    """fail closed：不合併、不重試。`reason` 是穩定代碼，`detail` 是給人看的說明。"""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


class RealGh:
    """以 `gh api` 子行程呼叫 GitHub REST（需環境變數 GH_TOKEN）。回傳解析後的 JSON（無內容＝None）；非 2xx／逾時 → GhError。"""

    def api(self, method: str, path: str, fields: dict[str, str] | None = None) -> Any:
        cmd = ["gh", "api", "-X", method, "-H", "Accept: application/vnd.github+json", path]
        for k, v in (fields or {}).items():
            cmd += ["-f", f"{k}={v}"]
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except (subprocess.TimeoutExpired, OSError) as e:
            raise GhError(None, f"gh api failed to run: {type(e).__name__}") from e
        out = (p.stdout or "").strip()
        if p.returncode != 0:
            m = re.search(r"\(HTTP (\d{3})\)", (p.stderr or "") + " " + out)
            status = int(m.group(1)) if m else None
            msg = ""
            try:
                body = json.loads(out) if out else {}
                if isinstance(body, dict):
                    msg = str(body.get("message") or "")
            except ValueError:
                pass
            raise GhError(status, msg or (p.stderr or "").strip()[:300] or "gh api error")
        if not out:
            return None
        try:
            return json.loads(out)
        except ValueError as e:
            raise GhError(None, "non-JSON response") from e


class Clock:
    def now(self) -> float:
        return time.monotonic()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


# ───────────────────────────── 純函式（白名單） ─────────────────────────────
def path_ok(p: object) -> bool:
    """data PR 的單一檔案路徑白名單：前綴 `data_cache/official/` ＋平放＋檔名正則；排除人工維護的 NOTICE.md、子目錄、`..`、絕對路徑。"""
    if not isinstance(p, str) or not p.startswith(PATH_PREFIX):
        return False
    rest = p[len(PATH_PREFIX):]
    if not rest or "/" in rest or "\\" in rest or "\x00" in rest:
        return False
    m = FILENAME_RE.fullmatch(rest)
    if m is None:
        return False
    day = m.group(4)
    if day is not None:
        try:
            datetime.date.fromisoformat(day)
        except ValueError:
            return False
    return True


def _is_bot_identity(user: object, name: object, email: object, *, allow_web_flow_merge: bool = False, parents: int = 1) -> bool:
    """commit 的 author／committer 是否為 github-actions[bot]。
    有 GitHub user 物件→只認 login＝BOT_LOGIN 且 type＝Bot（merge commit 且為 update-branch 產物時，committer 允許 web-flow）；
    無 user 物件（email 未綁定）→ 退而驗 git 名稱＋email 為 helper／標準 bot 位址。"""
    if isinstance(user, dict):
        login = user.get("login")
        if login == BOT_LOGIN and user.get("type") == "Bot":
            return True
        if allow_web_flow_merge and parents > 1 and login == WEB_FLOW_LOGIN:
            return True
        return False
    return user is None and name == BOT_NAME and email in BOT_EMAILS


# ───────────────────────────── 流程 ─────────────────────────────
class Ctx:
    def __init__(self, gh: Any, repo: str, *, live: bool, dry_run: bool, clock: Any):
        self.gh = gh
        self.repo = repo
        self.owner = repo.split("/", 1)[0]
        self.live = live
        self.dry_run = dry_run
        self.clock = clock
        self.evidence: dict[str, Any] = {}

    def get(self, path: str) -> Any:
        return self.gh.api("GET", f"/repos/{self.repo}{path}")


def validate_trigger(env: dict[str, str]) -> bool:
    """回傳 dry_run（True＝不得合併）。workflow_run：只信 publisher 的排程 run 且 success；workflow_dispatch：dry_run 輸入非 'false' 即 dry。"""
    event = env.get("EVENT_NAME", "")
    if event == "workflow_run":
        if env.get("WR_NAME") != PUBLISHER_NAME:
            raise Stop("trigger_name", f"workflow_run.name={env.get('WR_NAME')!r}")
        if env.get("WR_PATH") not in PUBLISHER_PATHS:
            raise Stop("trigger_path", f"workflow_run.path={env.get('WR_PATH')!r}")
        if env.get("WR_EVENT") != "schedule":
            raise Stop("trigger_event", f"workflow_run.event={env.get('WR_EVENT')!r}")
        if env.get("WR_CONCLUSION") != "success":
            raise Stop("trigger_conclusion", f"workflow_run.conclusion={env.get('WR_CONCLUSION')!r}")
        return False
    if event == "workflow_dispatch":
        return env.get("DRY_RUN_INPUT", "true") != "false"
    raise Stop("trigger_event_name", f"EVENT_NAME={event!r}")


def find_pr(ctx: Ctx) -> dict | None:
    """唯一符合條件的 open PR 的完整物件；沒有＝None（正常：當日無資料變更）；多於 1 個＝Stop。"""
    head = quote(f"{ctx.owner}:{BRANCH}", safe="")
    lst = ctx.get(f"/pulls?state=open&head={head}&base={BASE_BRANCH}&per_page=100")
    if not isinstance(lst, list):
        raise Stop("pr_list_shape")
    if len(lst) == 0:
        return None
    if len(lst) != 1:
        raise Stop("pr_count", f"open PR count={len(lst)}")
    number = lst[0].get("number") if isinstance(lst[0], dict) else None
    if not isinstance(number, int):
        raise Stop("pr_list_shape", "number")
    pr = ctx.get(f"/pulls/{number}")
    check_pr(ctx, pr)
    return pr


def check_pr(ctx: Ctx, pr: object) -> None:
    if not isinstance(pr, dict):
        raise Stop("pr_shape")
    base, head, user = pr.get("base") or {}, pr.get("head") or {}, pr.get("user") or {}
    hrepo = head.get("repo") or {}
    brepo = base.get("repo") or {}
    problems = []
    if pr.get("state") != "open":
        problems.append("state")
    if pr.get("draft") is not False:
        problems.append("draft")
    if pr.get("merged") is not False:
        problems.append("merged")
    if base.get("ref") != BASE_BRANCH or brepo.get("full_name") != ctx.repo:
        problems.append("base")
    if head.get("ref") != BRANCH:
        problems.append("head_ref")
    if hrepo.get("full_name") != ctx.repo or hrepo.get("fork") is not False:
        problems.append("head_repo_fork")
    if user.get("login") != BOT_LOGIN or user.get("type") != "Bot":
        problems.append("author")
    if not isinstance(head.get("sha"), str) or _SHA_RE.fullmatch(head["sha"]) is None:
        problems.append("head_sha")
    if not isinstance(pr.get("number"), int) or not isinstance(pr.get("changed_files"), int) or not isinstance(pr.get("commits"), int):
        problems.append("counts")
    if problems:
        raise Stop("pr_not_eligible", ",".join(problems))


def fetch_files(ctx: Ctx, number: int, changed_files: int) -> list[dict]:
    """完整分頁讀 files；超出上限、與 changed_files 不符、截斷、空集合一律 Stop。回傳可比較的正規化清單。"""
    if changed_files < 1 or changed_files > MAX_FILES:
        raise Stop("files_count", f"changed_files={changed_files}")
    out: list[dict] = []
    page = 1
    while True:
        chunk = ctx.get(f"/pulls/{number}/files?per_page=100&page={page}")
        if not isinstance(chunk, list):
            raise Stop("files_shape")
        out.extend(chunk)
        if len(out) > MAX_FILES:
            raise Stop("files_count", f">{MAX_FILES}")
        if len(chunk) < 100:
            break
        page += 1
        if page > 3:
            raise Stop("files_truncated")
    if len(out) < 1 or len(out) > MAX_FILES:
        raise Stop("files_count", f"n={len(out)}")
    if len(out) != changed_files:
        raise Stop("files_incomplete", f"api={len(out)} changed_files={changed_files}")
    norm = []
    for f in out:
        if not isinstance(f, dict):
            raise Stop("files_shape")
        name = f.get("filename")
        if not path_ok(name):
            raise Stop("path_not_allowed", repr(name))
        if f.get("previous_filename") is not None:
            raise Stop("rename_not_allowed", repr(name))
        if f.get("status") not in ("added", "modified"):
            raise Stop("status_not_allowed", f"{name}:{f.get('status')!r}")
        norm.append({"filename": name, "status": f["status"], "sha": f.get("sha"),
                     "additions": f.get("additions"), "deletions": f.get("deletions")})
    if len({n["filename"] for n in norm}) != len(norm):
        raise Stop("files_duplicate")
    return sorted(norm, key=lambda n: n["filename"])


def fetch_commits(ctx: Ctx, number: int, commits: int) -> list[str]:
    """D9：PR 內所有 commit 的 author／committer 必為 github-actions[bot]（update-branch 產生的 merge commit，committer 可為 web-flow）。"""
    if commits < 1 or commits > 100:
        raise Stop("commits_count", f"commits={commits}")
    lst = ctx.get(f"/pulls/{number}/commits?per_page=100")
    if not isinstance(lst, list) or len(lst) != commits:
        raise Stop("commits_incomplete", f"api={len(lst) if isinstance(lst, list) else None} pr={commits}")
    shas = []
    for c in lst:
        if not isinstance(c, dict) or not isinstance(c.get("sha"), str):
            raise Stop("commits_shape")
        info = c.get("commit") or {}
        parents = len(c.get("parents") or [])
        a, m = info.get("author") or {}, info.get("committer") or {}
        if not _is_bot_identity(c.get("author"), a.get("name"), a.get("email")):
            raise Stop("commit_author", c["sha"][:12])
        if not _is_bot_identity(c.get("committer"), m.get("name"), m.get("email"), allow_web_flow_merge=True, parents=parents):
            raise Stop("commit_committer", c["sha"][:12])
        shas.append(c["sha"])
    return shas


def check_contents(ctx: Ctx, files: list[dict], head_sha: str) -> dict[str, int]:
    """D10：每檔在 head SHA 上必須是合法 JSON，且大小不超過 MAX_FILE_BYTES。"""
    sizes: dict[str, int] = {}
    for f in files:
        path = f["filename"]
        item = ctx.get(f"/contents/{quote(path, safe='/')}?ref={head_sha}")
        if not isinstance(item, dict) or item.get("type") != "file" or item.get("encoding") != "base64":
            raise Stop("content_shape", path)
        size = item.get("size")
        if not isinstance(size, int) or size < 0 or size > MAX_FILE_BYTES:
            raise Stop("content_too_large", f"{path}:{size!r}")
        try:
            raw = base64.b64decode(item.get("content") or "", validate=False)
        except (binascii.Error, ValueError) as e:
            raise Stop("content_decode", path) from e
        if len(raw) != size or len(raw) > MAX_FILE_BYTES:
            raise Stop("content_size_mismatch", f"{path}:{len(raw)}!={size}")
        try:
            json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError, RecursionError) as e:
            raise Stop("content_not_json", path) from e
        sizes[path] = size
    return sizes


def base_tip(ctx: Ctx) -> str:
    ref = ctx.get(f"/git/ref/heads/{BASE_BRANCH}")
    sha = ((ref or {}).get("object") or {}).get("sha") if isinstance(ref, dict) else None
    if not isinstance(sha, str) or _SHA_RE.fullmatch(sha) is None:
        raise Stop("base_ref_shape")
    return sha


def behind_by(ctx: Ctx, head_sha: str) -> int:
    cmp_ = ctx.get(f"/compare/{BASE_BRANCH}...{head_sha}")
    n = cmp_.get("behind_by") if isinstance(cmp_, dict) else None
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise Stop("compare_shape")
    return n


def snapshot_of(ctx: Ctx, pr: dict) -> dict:
    n, head = pr["number"], pr["head"]["sha"]
    files = fetch_files(ctx, n, pr["changed_files"])
    commits = fetch_commits(ctx, n, pr["commits"])
    sizes = check_contents(ctx, files, head)
    return {"number": n, "head": head, "files": files, "commits": commits, "sizes": sizes, "base": base_tip(ctx),
            "mergeable_state": pr.get("mergeable_state"), "mergeable": pr.get("mergeable")}


def settle_mergeable(ctx: Ctx, number: int, current: str | None) -> str | None:
    """只做記錄、不當閘：GitHub 惰性計算 mergeable_state，剛取得時可能是 unknown；最多再讀 3 次（每次間隔 5 秒）。"""
    state = current
    for _ in range(3):
        if state not in (None, "unknown"):
            break
        ctx.clock.sleep(5)
        again = ctx.get(f"/pulls/{number}")
        state = again.get("mergeable_state") if isinstance(again, dict) else state
    return state


def same_pr_content(a: dict, b: dict) -> list[str]:
    """兩份快照在『會影響合併內容』的欄位上是否一致（base tip 與 mergeable_state 另行處理）。"""
    return [k for k in ("number", "head", "files", "commits", "sizes") if a[k] != b[k]]


def update_branch(ctx: Ctx, number: int, head_sha: str) -> str:
    """D3：以 expected_head_sha 做一次 update-branch；等待 PR head 改變後回傳新 head。衝突／拒絕＝Stop（不重試）。"""
    try:
        ctx.gh.api("PUT", f"/repos/{ctx.repo}/pulls/{number}/update-branch", {"expected_head_sha": head_sha})
    except GhError as e:
        raise Stop("update_branch_failed", f"status={e.status} message={e.message}") from e
    for _ in range(UPDATE_WAIT_TRIES):
        ctx.clock.sleep(UPDATE_WAIT_INTERVAL_S)
        pr = ctx.get(f"/pulls/{number}")
        new = ((pr or {}).get("head") or {}).get("sha") if isinstance(pr, dict) else None
        if isinstance(new, str) and new != head_sha:
            return new
    raise Stop("update_branch_timeout")


def _runs_ids(ctx: Ctx) -> dict[int, dict]:
    branch = quote(BRANCH, safe="")
    data = ctx.get(f"/actions/workflows/{PR_CHECK_WORKFLOW}/runs?event=workflow_dispatch&branch={branch}&per_page=100")
    runs = data.get("workflow_runs") if isinstance(data, dict) else None
    # 不以「筆數 ≥100」停擺：該分支跨日重用、每次 dispatch 都留一筆；新 run 一定是最新的，必在第一頁，
    # 而辨識只比較「dispatch 之前沒有、之後新增」的 id 集合（before／after 皆取同一頁）。
    if not isinstance(runs, list):
        raise Stop("runs_list_shape")
    return {r["id"]: r for r in runs if isinstance(r, dict) and isinstance(r.get("id"), int)}


def _verify_run(ctx: Ctx, run: dict, head_sha: str) -> None:
    problems = []
    if run.get("head_sha") != head_sha:
        problems.append("head_sha")
    if run.get("event") != "workflow_dispatch":
        problems.append("event")
    if run.get("path") not in (PR_CHECK_PATH, f"{PR_CHECK_PATH}@{BRANCH}", f"{PR_CHECK_PATH}@refs/heads/{BRANCH}"):
        problems.append("path")
    if run.get("run_attempt") != 1:
        problems.append("run_attempt")
    if run.get("head_branch") != BRANCH:
        problems.append("head_branch")
    if (run.get("repository") or {}).get("full_name") not in (None, ctx.repo):
        problems.append("repository")
    if problems:
        raise Stop("run_mismatch", ",".join(problems))


def dispatch_and_wait(ctx: Ctx, number: int, head_sha: str) -> dict:
    """dispatch pr-check 並綁定「這一次」的 run；回傳已驗證的 CI 證據（run id／五項 job／check-run app id 與結論）。"""
    before = set(_runs_ids(ctx))
    pre = ctx.get(f"/pulls/{number}")
    if ((pre or {}).get("head") or {}).get("sha") != head_sha:
        raise Stop("head_changed_before_dispatch")
    try:
        ctx.gh.api("POST", f"/repos/{ctx.repo}/actions/workflows/{PR_CHECK_WORKFLOW}/dispatches", {"ref": BRANCH})
    except GhError as e:
        raise Stop("dispatch_failed", f"status={e.status} message={e.message}") from e
    post = ctx.get(f"/pulls/{number}")
    if ((post or {}).get("head") or {}).get("sha") != head_sha:
        raise Stop("head_changed_after_dispatch")
    new: dict[int, dict] = {}
    for _ in range(DISPATCH_FIND_TRIES):
        ctx.clock.sleep(DISPATCH_FIND_INTERVAL_S)
        new = {i: r for i, r in _runs_ids(ctx).items() if i not in before}
        if len(new) >= 2:
            raise Stop("run_ambiguous", f"new runs={len(new)}")
        if len(new) == 1:
            ctx.clock.sleep(DISPATCH_FIND_INTERVAL_S // 2)           # 再看一次，確認仍恰一筆
            again = {i: r for i, r in _runs_ids(ctx).items() if i not in before}
            if again.keys() != new.keys():
                raise Stop("run_ambiguous", "new runs changed")
            break
    if len(new) != 1:
        raise Stop("run_not_found", f"new runs={len(new)}")
    run_id = next(iter(new))
    _verify_run(ctx, new[run_id], head_sha)
    deadline = ctx.clock.now() + CI_TIMEOUT_S
    run = new[run_id]
    while run.get("status") != "completed":
        if ctx.clock.now() > deadline:
            raise Stop("ci_timeout", f"run={run_id}")
        ctx.clock.sleep(POLL_INTERVAL_S)
        run = ctx.get(f"/actions/runs/{run_id}")
        if not isinstance(run, dict):
            raise Stop("run_shape")
    _verify_run(ctx, run, head_sha)                                   # 完成後再驗一次（run_attempt 不得被 re-run 改掉）
    return verify_ci(ctx, run, head_sha)


def _paged(ctx: Ctx, path_with_query: str, key: str) -> list[dict]:
    out: list[dict] = []
    page = 1
    while True:
        sep = "&" if "?" in path_with_query else "?"
        data = ctx.get(f"{path_with_query}{sep}per_page=100&page={page}")
        items = data.get(key) if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise Stop("paged_shape", key)
        out.extend(i for i in items if isinstance(i, dict))
        total = data.get("total_count")
        if len(items) < 100 or (isinstance(total, int) and len(out) >= total):
            return out
        page += 1
        if page > 5:
            raise Stop("paged_truncated", key)


def verify_ci(ctx: Ctx, run: dict, head_sha: str) -> dict:
    """D1：五項 job 各恰一筆且 conclusion 嚴格 success；並以 commits/{H}/check-runs 交叉驗證 app id 與 check_suite。"""
    run_id = run["id"]
    jobs = _paged(ctx, f"/actions/runs/{run_id}/jobs?filter=latest", "jobs")
    checks = _paged(ctx, f"/commits/{head_sha}/check-runs", "check_runs")
    suite = run.get("check_suite_id")
    evidence: dict[str, Any] = {"run_id": run_id, "check_suite_id": suite, "run_conclusion": run.get("conclusion"), "checks": {}}
    for name in REQUIRED_CHECKS:
        mine = [j for j in jobs if j.get("name") == name]
        if len(mine) != 1:
            raise Stop("job_count", f"{name!r}: {len(mine)}")
        job = mine[0]
        if job.get("status") != "completed" or job.get("conclusion") != "success":
            raise Stop("job_not_success", f"{name!r}: status={job.get('status')!r} conclusion={job.get('conclusion')!r}")
        crs = [c for c in checks if c.get("name") == name and (c.get("check_suite") or {}).get("id") == suite]
        if len(crs) != 1 or not isinstance(suite, int):
            raise Stop("check_run_count", f"{name!r}: {len(crs)}")
        cr = crs[0]
        if (cr.get("app") or {}).get("id") != GITHUB_ACTIONS_APP_ID:
            raise Stop("check_run_app", f"{name!r}: app={((cr.get('app') or {}).get('id'))!r}")
        if cr.get("status") != "completed" or cr.get("conclusion") != "success":
            raise Stop("check_run_not_success", f"{name!r}: {cr.get('conclusion')!r}")
        evidence["checks"][name] = {"app_id": GITHUB_ACTIONS_APP_ID, "conclusion": cr.get("conclusion"),
                                    "job_id_is_check_run_id": job.get("id") == cr.get("id")}
    return evidence


def run_flow(ctx: Ctx) -> dict:
    """回傳 outcome：{'kind': 'merged'|'would_merge'|'noop', ...}；不符＝raise Stop。"""
    pr = find_pr(ctx)
    if pr is None:
        return {"kind": "noop", "detail": "no open data PR"}
    snap = snapshot_of(ctx, pr)
    updates = 0
    notes: list[str] = []
    can_write = ctx.live and not ctx.dry_run                         # 只有 live 且非 dry run 才允許寫入 PR 分支（update-branch）或合併
    while True:
        ctx.evidence["head"] = snap["head"]
        behind = behind_by(ctx, snap["head"])
        ctx.evidence["behind_by"] = behind
        if behind > 0:
            if not can_write:
                notes.append(f"behind_by={behind}：non-live／dry-run 不執行 update-branch（live 且非 dry run 時會執行至多 {MAX_UPDATE_BRANCH} 次）")
            elif updates >= MAX_UPDATE_BRANCH:
                raise Stop("behind_after_update", f"behind_by={behind}")
            else:
                new_head = update_branch(ctx, snap["number"], snap["head"])
                updates += 1
                ctx.evidence["updated_branch"] = True
                pr = find_pr(ctx)
                if pr is None or pr["head"]["sha"] != new_head:
                    raise Stop("head_changed_after_update")
                snap = snapshot_of(ctx, pr)
                continue
        ci = dispatch_and_wait(ctx, snap["number"], snap["head"])
        ctx.evidence["ci"] = ci
        pr2 = find_pr(ctx)
        if pr2 is None:
            raise Stop("pr_vanished")
        post = snapshot_of(ctx, pr2)
        diff = same_pr_content(snap, post)
        if diff:
            raise Stop("changed_before_merge", ",".join(diff))
        ctx.evidence["mergeable_state"] = settle_mergeable(ctx, post["number"], post["mergeable_state"])
        ctx.evidence["mergeable"] = post["mergeable"]
        if post["base"] != snap["base"]:
            behind2 = behind_by(ctx, post["head"])
            ctx.evidence["behind_by_after_ci"] = behind2
            if behind2 > 0:
                if can_write and updates < MAX_UPDATE_BRANCH:
                    snap = post
                    continue
                if can_write:
                    raise Stop("base_moved_behind", f"behind_by={behind2}")
                notes.append(f"CI 期間 main 前移且落後 {behind2}：live 時會 update-branch 並重跑 CI")
        break
    ctx.evidence["files"] = [f["filename"] for f in snap["files"]]
    if not ctx.live or ctx.dry_run:
        return {"kind": "would_merge", "number": snap["number"], "head": snap["head"], "notes": notes}
    try:
        res = ctx.gh.api("PUT", f"/repos/{ctx.repo}/pulls/{snap['number']}/merge",
                         {"sha": snap["head"], "merge_method": MERGE_METHOD, "commit_title": MERGE_TITLE, "commit_message": MERGE_MESSAGE})
    except GhError as e:
        raise Stop("merge_failed", f"status={e.status} message={e.message}") from e
    if not isinstance(res, dict) or res.get("merged") is not True:
        raise Stop("merge_not_confirmed")
    ctx.evidence["merge_sha"] = res.get("sha")
    try:                                                              # D6：僅供資訊，不當 Gate
        ctx.gh.api("POST", f"/repos/{ctx.repo}/actions/workflows/{PR_CHECK_WORKFLOW}/dispatches", {"ref": BASE_BRANCH})
        ctx.evidence["main_ci_dispatched"] = True
    except GhError as e:
        ctx.evidence["main_ci_dispatched"] = f"failed status={e.status}"
    return {"kind": "merged", "number": snap["number"], "head": snap["head"], "notes": notes}


def _summary_lines(kind: str, ctx: Ctx | None, outcome: dict | None, stop: Stop | None) -> list[str]:
    lines = ["## 官方 TWSE 資料 PR 窄範圍自動合併", "", f"- {SUMMARY_NOTE}（DEC-231）"]
    if ctx is not None:
        lines.append(f"- 模式：{'LIVE（會合併）' if ctx.live and not ctx.dry_run else 'DRY-RUN（不合併）'}")
    lines.append(f"- 結果：**{kind}**")
    if stop is not None:
        lines.append(f"- 停止原因：`{stop.reason}` {stop.detail}")
    if outcome and outcome.get("notes"):
        lines += [f"- 備註：{n}" for n in outcome["notes"]]
    if ctx is not None:
        for k, v in ctx.evidence.items():
            lines.append(f"- {k}: `{json.dumps(v, ensure_ascii=False, sort_keys=True)}`")
    return lines


def main(argv: list[str] | None = None, *, gh: Any = None, env: dict[str, str] | None = None, clock: Any = None, out: Any = print) -> int:
    env = dict(os.environ) if env is None else env
    ctx: Ctx | None = None
    outcome: dict | None = None
    stop: Stop | None = None
    try:
        dry_run = validate_trigger(env)
        repo = env.get("GITHUB_REPOSITORY", "")
        if _REPO_RE.fullmatch(repo) is None:
            raise Stop("repo_env", repr(repo))
        live = env.get("MERGE_LIVE") == "true"
        ctx = Ctx(gh if gh is not None else RealGh(), repo, live=live, dry_run=dry_run, clock=clock if clock is not None else Clock())
        outcome = run_flow(ctx)
        kind = outcome["kind"]
    except Stop as e:
        stop, kind = e, "stopped"
    except GhError as e:
        stop, kind = Stop("gh_error", f"status={e.status} message={e.message}"), "stopped"
    lines = _summary_lines(kind, ctx, outcome, stop)
    for ln in lines:
        out(ln)
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines) + "\n")
        except OSError:
            pass
    return 1 if stop is not None else 0


if __name__ == "__main__":
    sys.exit(main())
