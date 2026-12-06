"""STK-TWSE-PR2 測試共用工具：注入式 fake `gh`（腳本的唯一 I/O 介面）＋假時鐘＋腳本突變載入器。

零網路：腳本只透過傳入的 `gh.api(method, path, fields)` 與 `clock.sleep/now` 與外界互動；這裡的 FakeGh 以固定劇本回應，
並把每一次呼叫記進 `calls`（method, path, fields）。未知路由一律 AssertionError（不靜默放行任何沒預期的呼叫）。
"""
from __future__ import annotations

import base64
import json
import re
import types
import zlib
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "merge_official_twse_data_pr.py"


def load_module(replacements: list[tuple[str, str]] | None = None, name: str = "merge_official_twse_data_pr_under_test") -> types.ModuleType:
    """載入腳本；`replacements`＝(舊, 新) 文字突變（每個舊字串必須在原始碼恰出現一次，否則 AssertionError——突變必須真的打到東西）。"""
    src = SCRIPT.read_text(encoding="utf-8")
    for old, new in replacements or []:
        assert src.count(old) == 1, ("mutation target must occur exactly once", old, src.count(old))
        src = src.replace(old, new)
    mod = types.ModuleType(name)
    mod.__file__ = str(SCRIPT)
    exec(compile(src, str(SCRIPT), "exec"), mod.__dict__)
    return mod


M = load_module()                                  # 原版（供常數）
REPO = "o/r"
BOT = M.BOT_LOGIN
HEAD = "a" * 40
HEAD2 = "b" * 40
MAIN = "c" * 40
MAIN2 = "d" * 40
NUMBER = 7
SUITE_BASE = 9000


def sha_of(i: int) -> str:
    return f"{i:040x}"


class RunawayLoop(RuntimeError):
    """FakeClock 的保險絲：睡眠次數超過上限＝腳本出現失控迴圈（突變負控以此偵測，不靠 OOM／無窮迴圈）。"""


class FakeClock:
    def __init__(self, max_sleeps: int = 3000) -> None:
        self.t = 1000.0
        self.slept: list[float] = []
        self.max_sleeps = max_sleeps

    def now(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        if len(self.slept) >= self.max_sleeps:
            raise RunawayLoop(f"more than {self.max_sleeps} sleeps")
        self.slept.append(s)
        self.t += s


def bot_user() -> dict:
    return {"login": BOT, "type": "Bot"}


def make_commit(sha: str, *, author: Any = "bot", committer: Any = "bot", parents: int = 1, name: str = BOT, email: str = M.BOT_EMAIL_HELPER) -> dict:
    def u(x: Any) -> Any:
        return bot_user() if x == "bot" else x
    return {"sha": sha, "author": u(author), "committer": u(committer), "parents": [{"sha": sha_of(100 + i)} for i in range(parents)],
            "commit": {"author": {"name": name, "email": email}, "committer": {"name": name, "email": email}}}


DEFAULT_FILES = [
    ("data_cache/official/twse_fmtqik.json", "modified"),
    ("data_cache/official/twse_fmtqik.body.json", "modified"),
    ("data_cache/official/twse_fmtqik.attempts.json", "modified"),
    ("data_cache/official/twse_fmtqik.snapshot.2026-12-04.body.json", "added"),
    ("data_cache/official/twse_mi5mins.json", "modified"),
    ("data_cache/official/twse_mi5mins.body.json", "modified"),
    ("data_cache/official/twse_mi5mins.attempts.json", "modified"),
    ("data_cache/official/twse_mi5mins.snapshot.2026-12-04.body.json", "added"),
]


class FakeGh:
    """可變的劇本式 fake gh。測試直接改屬性或掛 `hooks`（在每次呼叫處理前執行，可改狀態或 raise）。"""

    def __init__(self) -> None:
        self.repo = REPO
        self.calls: list[tuple[str, str, dict | None]] = []
        self.hooks: list[Callable[[FakeGh, str, str, dict | None], None]] = []
        self.pr_list_count = 1                       # list 端點回幾筆
        self.head = HEAD
        self.main_sha = MAIN
        self.behind = 0
        self.pr: dict[str, Any] = {
            "number": NUMBER, "state": "open", "draft": False, "merged": False,
            "base": {"ref": "main", "repo": {"full_name": REPO}},
            "head": {"ref": M.BRANCH, "sha": HEAD, "repo": {"full_name": REPO, "fork": False}},
            "user": bot_user(), "mergeable_state": "clean", "mergeable": True,
        }
        self.files: list[dict] = [self.mk_file(n, s) for n, s in DEFAULT_FILES]
        self.changed_files_override: int | None = None
        self.commits: list[dict] = [make_commit(sha_of(1))]
        self.commits_count_override: int | None = None
        self.contents: dict[str, bytes] = {f["filename"]: b'[{"as_of":"2026-12-04","n":1}]' for f in self.files}
        self.content_overrides: dict[str, dict] = {}
        self.existing_runs: list[dict] = []
        self.runs: dict[int, dict] = {}
        self.next_run_id = 5000
        self.dispatch_creates = 1
        self.run_polls_needed = 2
        self.run_polls: dict[int, int] = {}
        self.last_polled = 0
        self.run_overrides: dict[str, Any] = {}      # 套在新建 run 上的欄位
        self.job_conclusions: dict[str, str] = {}    # name -> conclusion（預設 success）
        self.extra_jobs: list[dict] = []
        self.drop_jobs: set[str] = set()
        self.check_app_id: dict[str, int] = {}
        self.check_suite_override: dict[str, int] = {}
        self.drop_check_runs: set[str] = set()
        self.errors: list[tuple[str, str, Any]] = []     # (method, regex on path, GhError)
        self.update_branch_conflict = False
        self.update_changes_head = True
        self.merge_response: Any = None
        # 以 ref／sha 區分內容的模式（負控用）：True＝contents 對「不是 head 的 ref」回 main_contents、check-runs 對「不是 head 的 sha」回全綠；
        # False（預設）＝腳本對非 head 的 ref／sha 發出請求就是 AssertionError（MF-1：D10 必須驗 PR head 上的內容）。
        self.serve_by_ref = False
        self.main_contents: dict[str, bytes] = {}
        self.head_check_conclusions: dict[str, str] = {}   # 只影響 head 的 check-run conclusion（job 仍全綠）
        self.extra_check_runs: list[dict] = []
        self.completed_overrides: dict[str, Any] = {}      # run 完成時才套上的欄位（例：run_attempt 被 re-run 改成 2）

    # ── 劇本建構 ──
    @staticmethod
    def mk_file(name: str, status: str = "modified", **extra: Any) -> dict:
        f = {"filename": name, "status": status, "sha": sha_of(zlib.crc32(name.encode())), "additions": 3, "deletions": 1}
        f.update(extra)
        return f

    def set_files(self, files: list[dict]) -> None:
        self.files = files
        for f in files:
            self.contents.setdefault(f["filename"], b"[]")

    @property
    def merge_puts(self) -> list[tuple[str, str, dict | None]]:
        return [c for c in self.calls if c[0] == "PUT" and c[1].endswith("/merge")]

    @property
    def writes(self) -> list[tuple[str, str, dict | None]]:
        return [c for c in self.calls if c[0] != "GET"]

    def count(self, method: str, pattern: str) -> int:
        return sum(1 for m, p, _ in self.calls if m == method and re.search(pattern, p))

    # ── gh.api ──
    def api(self, method: str, path: str, fields: dict | None = None) -> Any:
        self.calls.append((method, path, dict(fields) if fields else None))
        for h in list(self.hooks):
            h(self, method, path, fields)
        for m, rx, err in self.errors:
            if m == method and re.search(rx, path):
                raise err
        pre = f"/repos/{self.repo}"
        assert path.startswith(pre), path
        p = path[len(pre):]
        pth, _, query = p.partition("?")
        q = dict(kv.split("=", 1) for kv in query.split("&") if "=" in kv)
        if method == "GET":
            return self._get(pth, q, query)
        if method == "POST":
            return self._post(pth, fields)
        if method == "PUT":
            return self._put(pth, fields)
        raise AssertionError((method, path))

    def _pr_obj(self) -> dict:
        pr = json.loads(json.dumps(self.pr))
        pr["head"]["sha"] = self.head
        pr["changed_files"] = len(self.files) if self.changed_files_override is None else self.changed_files_override
        pr["commits"] = len(self.commits) if self.commits_count_override is None else self.commits_count_override
        return pr

    def _get(self, pth: str, q: dict, query: str) -> Any:
        if pth == "/pulls":
            return [{"number": NUMBER} for _ in range(self.pr_list_count)]
        if pth == f"/pulls/{NUMBER}":
            return self._pr_obj()
        m = re.fullmatch(rf"/pulls/{NUMBER}/files", pth)
        if m:
            page, per = int(q.get("page", 1)), int(q.get("per_page", 30))
            return self.files[(page - 1) * per: page * per]
        if pth == f"/pulls/{NUMBER}/commits":
            return self.commits
        if pth.startswith("/contents/"):
            path = pth[len("/contents/"):]
            if path in self.content_overrides:
                return self.content_overrides[path]
            ref = q.get("ref")
            if ref != self.head:
                assert self.serve_by_ref, ("contents must be read at the PR head SHA", ref, self.head)
                raw = self.main_contents.get(path, b"[]")
            else:
                raw = self.contents[path]
            return {"type": "file", "encoding": "base64", "size": len(raw), "content": base64.b64encode(raw).decode()}
        if pth == "/git/ref/heads/main":
            return {"object": {"sha": self.main_sha}}
        m = re.fullmatch(r"/compare/main\.\.\.([0-9a-f]{40})", pth)
        if m:
            return {"behind_by": self.behind}
        if pth == f"/actions/workflows/{M.PR_CHECK_WORKFLOW}/runs":
            assert q.get("event") == "workflow_dispatch" and "branch=" in query, query   # D：找 run 必須以 event 過濾
            allruns = self.existing_runs + list(self.runs.values())
            return {"total_count": len(allruns), "workflow_runs": allruns}
        m = re.fullmatch(r"/actions/runs/(\d+)", pth)
        if m:
            rid = int(m.group(1))
            self.run_polls[rid] = self.run_polls.get(rid, 0) + 1
            self.last_polled = rid
            if self.run_polls[rid] >= self.run_polls_needed:
                self.runs[rid]["status"] = "completed"
                self.runs[rid]["conclusion"] = "success"
                self.runs[rid].update(self.completed_overrides)
            return dict(self.runs[rid])
        m = re.fullmatch(r"/actions/runs/(\d+)/jobs", pth)
        if m:
            jobs = self._jobs()
            return {"total_count": len(jobs), "jobs": jobs}
        m = re.fullmatch(r"/commits/([^/]+)/check-runs", pth)
        if m:
            if m.group(1) != self.head:
                assert self.serve_by_ref, ("check-runs must be read at the PR head SHA", m.group(1), self.head)
                crs = self._check_runs(green=True)
            else:
                crs = self._check_runs()
            return {"total_count": len(crs), "check_runs": crs}
        raise AssertionError(("unexpected GET", pth))

    def _jobs(self) -> list[dict]:
        out = []
        for i, name in enumerate(M.REQUIRED_CHECKS):
            if name in self.drop_jobs:
                continue
            out.append({"id": 100 + i, "name": name, "status": "completed", "conclusion": self.job_conclusions.get(name, "success")})
        return out + self.extra_jobs

    def _suite(self) -> int:
        return self.runs[self.last_polled]["check_suite_id"] if self.runs else SUITE_BASE

    def _check_runs(self, green: bool = False) -> list[dict]:
        out = []
        for i, name in enumerate(M.REQUIRED_CHECKS):
            if name in self.drop_check_runs:
                continue
            concl = "success" if green else self.head_check_conclusions.get(name, self.job_conclusions.get(name, "success"))
            out.append({"id": 100 + i, "name": name, "status": "completed", "conclusion": concl,
                        "app": {"id": self.check_app_id.get(name, M.GITHUB_ACTIONS_APP_ID)},
                        "check_suite": {"id": self.check_suite_override.get(name, self._suite())}})
        extras = [] if green else [{"id": 900 + i, "status": "completed", "conclusion": "success", "app": {"id": M.GITHUB_ACTIONS_APP_ID},
                                    "check_suite": {"id": self._suite()}, **e} for i, e in enumerate(self.extra_check_runs)]
        return out + extras

    def _post(self, pth: str, fields: dict | None) -> Any:
        assert pth == f"/actions/workflows/{M.PR_CHECK_WORKFLOW}/dispatches", pth
        assert fields and "ref" in fields
        if fields["ref"] == M.BRANCH:
            for _ in range(self.dispatch_creates):
                rid = self.next_run_id
                self.next_run_id += 1
                run = {"id": rid, "head_sha": self.head, "event": "workflow_dispatch", "path": M.PR_CHECK_PATH, "run_attempt": 1,
                       "head_branch": M.BRANCH, "status": "queued", "conclusion": None, "check_suite_id": SUITE_BASE + rid,
                       "repository": {"full_name": REPO}}
                run.update(self.run_overrides)
                self.runs[rid] = run
        return None

    def _put(self, pth: str, fields: dict | None) -> Any:
        if pth == f"/pulls/{NUMBER}/update-branch":
            assert fields and fields.get("expected_head_sha") == self.head
            if self.update_branch_conflict:
                raise M.GhError(422, "merge conflict between base and head")
            if self.update_changes_head:
                self.head = HEAD2
                self.behind = 0
                self.commits = self.commits + [make_commit(sha_of(2), committer={"login": "web-flow", "type": "User"}, parents=2)]
            return {"message": "Updating pull request branch."}
        if pth == f"/pulls/{NUMBER}/merge":
            return self.merge_response if self.merge_response is not None else {"merged": True, "sha": sha_of(777), "message": "ok"}
        raise AssertionError(("unexpected PUT", pth))


# ── 執行器 ──
def wr_env(**over: str) -> dict[str, str]:
    env = {"EVENT_NAME": "workflow_run", "WR_NAME": M.PUBLISHER_NAME, "WR_EVENT": "schedule", "WR_CONCLUSION": "success",
           "WR_PATH": M.PUBLISHER_PATHS[0], "GITHUB_REPOSITORY": REPO, "MERGE_LIVE": "true"}
    env.update(over)
    return env


def dispatch_env(dry_run: str = "false", **over: str) -> dict[str, str]:
    env = {"EVENT_NAME": "workflow_dispatch", "DRY_RUN_INPUT": dry_run, "GITHUB_REPOSITORY": REPO, "MERGE_LIVE": "true"}
    env.update(over)
    return env


def run_main(gh: FakeGh, env: dict[str, str] | None = None, mod: types.ModuleType | None = None,
             clock: FakeClock | None = None) -> tuple[int, list[str], FakeClock]:
    mod = mod or M
    clock = clock or FakeClock()
    lines: list[str] = []
    rc = mod.main(gh=gh, env=env if env is not None else wr_env(), clock=clock, out=lines.append)
    return rc, lines, clock
