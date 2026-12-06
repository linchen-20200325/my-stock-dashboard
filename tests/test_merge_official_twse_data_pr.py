"""STK-TWSE-PR2：scripts/merge_official_twse_data_pr.py 的場景表＋負控（突變）＋常數一致（drift）測試。

全部使用注入的 fake `gh` 與假時鐘（見 tests/_merge_official_twse_testkit.py）；零網路、零真實 GitHub 呼叫。
負控：每一道閘以文字突變拿掉，對應場景必須由「被擋」變成「合併／缺欄位」（突變不留在提交）。
"""
from __future__ import annotations

import re

import pytest

from tests._merge_official_twse_testkit import (
    HEAD, HEAD2, MAIN, MAIN2, NUMBER, ROOT, FakeClock, FakeGh, M, RunawayLoop, dispatch_env, load_module, make_commit, run_main, sha_of, wr_env,
)

GhError = M.GhError


def merged(gh: FakeGh) -> bool:
    return len(gh.merge_puts) > 0


def stopped_reason(lines: list[str]) -> str | None:
    for ln in lines:
        m = re.search(r"停止原因：`([a-z_0-9]+)`", ln)
        if m:
            return m.group(1)
    return None


def good() -> FakeGh:
    return FakeGh()


# ─────────────────────────── path_ok 純函式 ───────────────────────────
@pytest.mark.parametrize("p", [
    "data_cache/official/twse_fmtqik.json", "data_cache/official/twse_fmtqik.body.json", "data_cache/official/twse_fmtqik.attempts.json",
    "data_cache/official/twse_mi5mins.json", "data_cache/official/twse_mi5mins.body.json", "data_cache/official/twse_mi5mins.attempts.json",
    "data_cache/official/twse_fmtqik.snapshot.2026-12-04.body.json", "data_cache/official/twse_mi5mins.snapshot.2026-12-04.body.json",
])
def test_path_ok_accepts_the_known_cache_files(p):
    assert M.path_ok(p)


@pytest.mark.parametrize("p", [
    "src/x.py", "data_cache/other/x", "data_cache/officialx/y", "data_cache/official/../x", "data_cache/official/NOTICE.md",
    "data_cache/official/sub/twse_fmtqik.json", "/data_cache/official/twse_fmtqik.json", "data_cache/official/", "data_cache/official",
    "data_cache/official/twse_fmtqik.parquet", "data_cache/official/twse_other.json", "data_cache/official/twse_fmtqik.snapshot.2026-13-45.body.json",
    "data_cache/official/twse_fmtqik.snapshot.２０２６-12-04.body.json", "data_cache/official/twse_fmtqik.json\n", "data_cache/official/.hidden.json",
    "abcdefghijklmnopqrsttwse_fmtqik.json", "data_cache/official\\twse_fmtqik.json", None, 3,
    "data_cache/official/twse_fmtqik.snapshot.2026-12-04.attempts.json", "data_cache/official/twse_fmtqik.body.json.bak",
])
def test_path_ok_rejects_everything_else(p):
    assert not M.path_ok(p)


# ─────────────────────────── 成功路徑 ───────────────────────────
def test_live_success_merges_exactly_once_bound_to_the_verified_head():
    gh = good()
    rc, lines, _ = run_main(gh, wr_env())
    assert rc == 0
    assert len(gh.merge_puts) == 1
    method, path, fields = gh.merge_puts[0]
    assert path == f"/repos/o/r/pulls/{NUMBER}/merge"
    assert fields["sha"] == HEAD and fields["merge_method"] == "squash"
    assert fields["commit_title"] == M.MERGE_TITLE and fields["commit_message"] == M.MERGE_MESSAGE
    for forbidden in ("Co-Authored-By", "Claude", "session", "🤖", "noreply@anthropic"):
        assert forbidden.lower() not in (fields["commit_title"] + fields["commit_message"]).lower()
    # 序列：dispatch(BRANCH) 與 check-runs 讀取都在 merge 之前；merge 之後才 dispatch main（資訊性）
    seq = [(c[0], c[1]) for c in gh.calls]
    i_dispatch = next(i for i, c in enumerate(gh.calls) if c[0] == "POST" and c[2] == {"ref": M.BRANCH})
    i_checks = next(i for i, c in enumerate(gh.calls) if "/check-runs" in c[1])
    i_merge = next(i for i, c in enumerate(gh.calls) if c[0] == "PUT" and c[1].endswith("/merge"))
    i_main = next(i for i, c in enumerate(gh.calls) if c[0] == "POST" and c[2] == {"ref": "main"})
    assert i_dispatch < i_checks < i_merge < i_main, seq
    assert any("依 DEC-231" in ln for ln in lines)
    assert not any(c[0] in ("DELETE", "PATCH") for c in gh.calls)


def test_dispatch_run_is_found_with_event_filter_and_bound_to_head():
    gh = good()
    run_main(gh, wr_env())
    runs_gets = [c[1] for c in gh.calls if c[0] == "GET" and "/workflows/pr-check.yml/runs" in c[1]]
    assert runs_gets and all("event=workflow_dispatch" in p and "branch=auto%2Fdata-official-twse" in p for p in runs_gets)


def test_non_live_runs_everything_read_only_and_never_merges_and_records_evidence():
    gh = good()
    rc, lines, _ = run_main(gh, wr_env(MERGE_LIVE="false"))
    assert rc == 0 and not merged(gh)
    assert gh.count("POST", r"/dispatches") == 1                      # 只 dispatch 了 PR 分支的 CI，沒有 main 的
    assert not any(c[0] == "PUT" for c in gh.calls)
    text = "\n".join(lines)
    assert "would_merge" in text and "DRY-RUN" in text
    assert "mergeable_state" in text and "clean" in text
    assert "run_id" in text and "15368" in text and "ui2-browser-gate" in text


def test_unknown_mergeable_state_is_re_read_for_the_record_but_never_gates():
    gh = good()
    gh.pr["mergeable_state"] = "unknown"
    seen = {"n": 0}

    def hook(g, m, p, f):
        if m == "GET" and p.endswith(f"/pulls/{NUMBER}"):
            seen["n"] += 1
            if seen["n"] >= 6:
                g.pr["mergeable_state"] = "clean"
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh, wr_env(MERGE_LIVE="false"))
    assert rc == 0 and not merged(gh)
    assert any("mergeable_state" in ln for ln in lines)
    gh2 = good()
    gh2.pr["mergeable_state"] = "blocked"                                    # 記錄但不當閘：live 時由 merge API／branch protection 自己拒絕
    assert run_main(gh2)[0] == 0 and merged(gh2)


@pytest.mark.parametrize("env", [
    dispatch_env("true"),                       # 手動 dry_run=true，MERGE_LIVE=true
    dispatch_env("false", MERGE_LIVE="false"),  # 手動 dry_run=false，但 MERGE_LIVE=false
    dispatch_env("false", MERGE_LIVE=""),
    dispatch_env("false", MERGE_LIVE="TRUE"),   # 只認恰為 'true'
    wr_env(MERGE_LIVE="false"),
    wr_env(MERGE_LIVE="1"),
])
def test_no_merge_unless_live_and_not_dry_run(env):
    gh = good()
    rc, _, _ = run_main(gh, env)
    assert rc == 0 and not merged(gh)


def test_dispatch_with_dry_run_false_and_live_true_does_merge():
    gh = good()
    rc, _, _ = run_main(gh, dispatch_env("false"))
    assert rc == 0 and merged(gh)


def test_missing_dry_run_input_is_dry():
    env = dispatch_env("false")
    del env["DRY_RUN_INPUT"]
    gh = good()
    assert run_main(gh, env)[0] == 0 and not merged(gh)


# ─────────────────────────── 入口 ───────────────────────────
@pytest.mark.parametrize("over", [
    {"WR_NAME": "Some Other Workflow"}, {"WR_NAME": M.PUBLISHER_NAME + " "}, {"WR_PATH": ".github/workflows/other.yml"},
    {"WR_PATH": ""}, {"WR_EVENT": "workflow_dispatch"}, {"WR_EVENT": "push"}, {"WR_EVENT": "pull_request"},
    {"WR_CONCLUSION": "failure"}, {"WR_CONCLUSION": "cancelled"}, {"WR_CONCLUSION": ""}, {"EVENT_NAME": "push"}, {"EVENT_NAME": "pull_request_target"},
    {"EVENT_NAME": ""}, {"GITHUB_REPOSITORY": "bad repo"},
])
def test_bad_trigger_stops_before_any_api_call(over):
    gh = good()
    rc, _, _ = run_main(gh, wr_env(**over))
    assert rc == 1 and gh.calls == []


# ─────────────────────────── 唯一 PR ───────────────────────────
def test_no_open_pr_is_a_clean_noop_without_dispatch():
    gh = good()
    gh.pr_list_count = 0
    rc, lines, _ = run_main(gh)
    assert rc == 0 and "noop" in "\n".join(lines) and gh.writes == []


def test_two_open_prs_fails_closed():
    gh = good()
    gh.pr_list_count = 2
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "pr_count" and gh.writes == []


@pytest.mark.parametrize("name,fn", [
    ("fork", lambda pr: pr["head"]["repo"].update(full_name="evil/r", fork=True)),
    ("fork-flag-only", lambda pr: pr["head"]["repo"].update(fork=True)),
    ("head-repo-null", lambda pr: pr["head"].update(repo=None)),
    ("author-human", lambda pr: pr.update(user={"login": "octocat", "type": "User"})),
    ("author-bot-lookalike", lambda pr: pr.update(user={"login": "github-actions[bot]", "type": "User"})),
    ("author-other-bot", lambda pr: pr.update(user={"login": "dependabot[bot]", "type": "Bot"})),
    ("draft", lambda pr: pr.update(draft=True)),
    ("draft-missing", lambda pr: pr.pop("draft")),
    ("closed", lambda pr: pr.update(state="closed")),
    ("merged", lambda pr: pr.update(merged=True)),
    ("base-not-main", lambda pr: pr["base"].update(ref="release")),
    ("head-ref", lambda pr: pr["head"].update(ref="auto/data-other")),
])
def test_pr_eligibility_each_condition_blocks_everything(name, fn):
    gh = good()
    fn(gh.pr)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "pr_not_eligible", name
    assert gh.writes == []


def test_malformed_head_sha_blocks_everything():
    gh = good()
    gh.head = "abc"
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "pr_not_eligible" and gh.writes == []


# ─────────────────────────── 檔案白名單 ───────────────────────────
BAD_PATHS = ["src/x.py", "data_cache/other/x", "data_cache/officialx/y", "data_cache/official/../x", "data_cache/official/NOTICE.md",
             "data_cache/official/sub/twse_fmtqik.json", "/etc/passwd", ".github/workflows/pr-check.yml", "scripts/publish_data_pr.py"]


@pytest.mark.parametrize("bad", BAD_PATHS)
def test_one_out_of_bounds_file_blocks_the_whole_pr(bad):
    gh = good()
    gh.set_files(gh.files + [FakeGh.mk_file(bad, "added")])
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "path_not_allowed" and gh.writes == []


@pytest.mark.parametrize("extra", [
    {"previous_filename": "data_cache/official/twse_old.json", "status": "renamed"},
    {"previous_filename": "data_cache/official/twse_fmtqik.json"},
])
def test_rename_is_rejected_even_inside_the_prefix(extra):
    gh = good()
    gh.files[0].update(extra)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) in ("rename_not_allowed", "status_not_allowed") and gh.writes == []


@pytest.mark.parametrize("status", ["removed", "renamed", "copied", "changed", "unchanged", None])
def test_only_added_and_modified_are_allowed(status):
    gh = good()
    gh.files[0]["status"] = status
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "status_not_allowed" and gh.writes == []


def test_zero_files_is_rejected():
    gh = good()
    gh.set_files([])
    gh.changed_files_override = 0
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "files_count" and gh.writes == []


def test_truncated_file_list_is_rejected():
    gh = good()
    gh.changed_files_override = len(gh.files) + 1          # PR 說有更多檔，API 只回部分＝截斷／不完整
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "files_incomplete" and gh.writes == []


def test_more_files_than_the_pr_claims_is_rejected():
    gh = good()
    gh.changed_files_override = len(gh.files) - 1
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "files_incomplete" and gh.writes == []


def test_more_than_max_files_is_rejected():
    gh = good()
    names = [f"data_cache/official/twse_fmtqik.snapshot.2026-11-{d:02d}.body.json" for d in range(1, 18)]
    gh.set_files([FakeGh.mk_file(n, "added") for n in names])
    assert len(names) > M.MAX_FILES
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "files_count" and gh.writes == []


def test_duplicate_filenames_are_rejected():
    gh = good()
    gh.set_files(gh.files + [dict(gh.files[0])])
    rc, lines, _ = run_main(gh)
    assert rc == 1 and gh.writes == []


def test_exactly_max_files_is_accepted():
    gh = good()
    names = [f"data_cache/official/twse_fmtqik.snapshot.2026-11-{d:02d}.body.json" for d in range(1, M.MAX_FILES + 1)]
    gh.set_files([FakeGh.mk_file(n, "added") for n in names])
    rc, _, _ = run_main(gh)
    assert rc == 0 and merged(gh)


# ─────────────────────────── commit 作者 ───────────────────────────
def test_non_bot_commit_author_is_rejected():
    gh = good()
    gh.commits = [make_commit(sha_of(1)), make_commit(sha_of(2), author={"login": "octocat", "type": "User"})]
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "commit_author" and gh.writes == []


def test_non_bot_committer_is_rejected():
    gh = good()
    gh.commits = [make_commit(sha_of(1), committer={"login": "octocat", "type": "User"})]
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "commit_committer" and gh.writes == []


def test_web_flow_committer_is_only_tolerated_on_merge_commits():
    gh = good()
    gh.commits = [make_commit(sha_of(1), committer={"login": "web-flow", "type": "User"}, parents=1)]
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "commit_committer"
    gh2 = good()
    gh2.commits = [make_commit(sha_of(1)), make_commit(sha_of(2), committer={"login": "web-flow", "type": "User"}, parents=2)]
    assert run_main(gh2)[0] == 0 and merged(gh2)


def test_unlinked_author_falls_back_to_git_identity():
    gh = good()
    gh.commits = [make_commit(sha_of(1), author=None, committer=None)]               # 無 GitHub user 物件、git 名稱／email 是 helper 的 bot
    assert run_main(gh)[0] == 0 and merged(gh)
    gh2 = good()
    gh2.commits = [make_commit(sha_of(1), author=None, committer=None, name="Mallory", email="m@example.com")]
    rc, lines, _ = run_main(gh2)
    assert rc == 1 and stopped_reason(lines) == "commit_author" and not merged(gh2)


def test_commit_list_must_match_pr_commit_count():
    gh = good()
    gh.commits_count_override = 3
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "commits_incomplete" and gh.writes == []


# ─────────────────────────── 內容 D10 ───────────────────────────
def test_non_json_file_is_rejected():
    gh = good()
    gh.contents[gh.files[0]["filename"]] = b"<html>not json"
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "content_not_json" and gh.writes == []


def test_oversize_file_is_rejected():
    gh = good()
    gh.contents[gh.files[0]["filename"]] = b"[" + b"0," * M.MAX_FILE_BYTES + b"0]"
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "content_too_large" and gh.writes == []


def test_file_exactly_at_the_limit_is_accepted():
    gh = good()
    body = b"[" + b"0," * ((M.MAX_FILE_BYTES - 3) // 2) + b"0]"
    body = body + b" " * (M.MAX_FILE_BYTES - len(body))
    assert len(body) == M.MAX_FILE_BYTES
    gh.contents[gh.files[0]["filename"]] = body
    assert run_main(gh)[0] == 0 and merged(gh)


@pytest.mark.parametrize("item", [
    {"type": "dir"}, {"type": "file", "encoding": "none", "size": 5, "content": ""},
    {"type": "file", "encoding": "base64", "size": "x", "content": ""},
    {"type": "file", "encoding": "base64", "size": 99, "content": "W10="},          # 宣稱大小與內容不符
])
def test_odd_content_responses_are_rejected(item):
    gh = good()
    gh.content_overrides[gh.files[0]["filename"]] = item
    rc, _, _ = run_main(gh)
    assert rc == 1 and gh.writes == []


def test_invalid_utf8_is_rejected():
    gh = good()
    gh.contents[gh.files[0]["filename"]] = b"[\xff\xfe]"
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "content_not_json" and gh.writes == []


# ─────────────────────────── CI（D1） ───────────────────────────
@pytest.mark.parametrize("name", list(M.REQUIRED_CHECKS))
def test_each_required_check_missing_from_jobs_blocks_merge(name):
    gh = good()
    gh.drop_jobs.add(name)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "job_count" and not merged(gh)


@pytest.mark.parametrize("name", list(M.REQUIRED_CHECKS))
def test_each_required_check_missing_from_check_runs_blocks_merge(name):
    gh = good()
    gh.drop_check_runs.add(name)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "check_run_count" and not merged(gh)


@pytest.mark.parametrize("name", list(M.REQUIRED_CHECKS))
@pytest.mark.parametrize("conclusion", ["failure", "skipped", "neutral", "cancelled", "timed_out", "action_required", None])
def test_any_non_success_conclusion_blocks_merge_including_slow_tests(name, conclusion):
    gh = good()
    gh.job_conclusions[name] = conclusion
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "job_not_success" and not merged(gh)


def test_duplicate_job_name_with_a_later_red_one_blocks_merge():
    gh = good()
    gh.extra_jobs = [{"id": 999, "name": "ui2-browser-gate", "status": "completed", "conclusion": "failure"}]
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "job_count" and not merged(gh)


def test_check_run_from_another_app_blocks_merge():
    gh = good()
    gh.check_app_id["ui2-browser-gate"] = 12345
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "check_run_app" and not merged(gh)


def test_check_run_from_another_suite_blocks_merge():
    gh = good()
    gh.check_suite_override["Fast checks (pytest unit, ~30s)"] = 1
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "check_run_count" and not merged(gh)


# ─────────────────────────── run 綁定 ───────────────────────────
@pytest.mark.parametrize("over,reason", [
    ({"head_sha": "9" * 40}, "run_mismatch"), ({"event": "pull_request"}, "run_mismatch"), ({"event": "push"}, "run_mismatch"),
    ({"path": ".github/workflows/other.yml"}, "run_mismatch"), ({"run_attempt": 2}, "run_mismatch"), ({"head_branch": "main"}, "run_mismatch"),
    ({"repository": {"full_name": "evil/r"}}, "run_mismatch"),
])
def test_run_attributes_must_match(over, reason):
    gh = good()
    gh.run_overrides = over
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == reason and not merged(gh)


def test_no_new_run_after_dispatch_fails_closed():
    gh = good()
    gh.dispatch_creates = 0
    rc, lines, clock = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "run_not_found" and not merged(gh)
    assert len(clock.slept) == M.DISPATCH_FIND_TRIES


def test_two_new_runs_after_dispatch_fails_closed():
    gh = good()
    gh.dispatch_creates = 2
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "run_ambiguous" and not merged(gh)


def test_stale_existing_runs_are_not_mistaken_for_the_new_one():
    gh = good()
    gh.existing_runs = [{"id": 1, "head_sha": HEAD, "event": "workflow_dispatch", "path": M.PR_CHECK_PATH, "run_attempt": 1,
                         "head_branch": M.BRANCH, "status": "completed", "conclusion": "success", "check_suite_id": 1}]
    rc, _, _ = run_main(gh)
    assert rc == 0 and merged(gh)
    assert gh.count("GET", r"/actions/runs/1(/|$)") == 0                     # 從沒去讀舊 run


def test_dispatch_api_error_is_recorded_and_stops():
    gh = good()
    gh.errors.append(("POST", r"/dispatches", GhError(403, "Resource not accessible by integration")))
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "dispatch_failed" and not merged(gh)
    assert any("403" in ln for ln in lines)


def test_ci_timeout_never_merges():
    gh = good()
    gh.run_polls_needed = 10 ** 9
    rc, lines, clock = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "ci_timeout" and not merged(gh)
    assert clock.t - 1000 >= M.CI_TIMEOUT_S


# ─────────────────────────── 變動偵測 ───────────────────────────
def test_head_change_right_after_dispatch_stops():
    gh = good()
    gh.hooks.append(lambda g, m, p, f: g.__setattr__("head", HEAD2) if (m == "POST" and f == {"ref": M.BRANCH}) else None)
    # 在處理 POST 之前就改 head → run 的 head_sha 與 POST 後的 PR head 都是 HEAD2，但快照是 HEAD
    rc, lines, _ = run_main(gh)
    assert rc == 1 and not merged(gh)
    assert stopped_reason(lines) in ("head_changed_after_dispatch", "run_mismatch")


def test_head_change_before_dispatch_stops():
    gh = good()
    state = {"n": 0}

    def hook(g, m, p, f):
        if m == "GET" and p.endswith(f"/pulls/{NUMBER}"):
            state["n"] += 1
            if state["n"] >= 2:                                              # 第 1 次是 find_pr；第 2 次是 dispatch 前的 head 重驗
                g.head = HEAD2
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "head_changed_before_dispatch" and not merged(gh)
    assert gh.count("POST", r"/dispatches") == 0


def test_files_changed_during_ci_stops_before_merge():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p):
            g.files[0]["sha"] = "f" * 40                                    # CI 期間檔案內容被改
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "changed_before_merge" and not merged(gh)


def test_new_file_added_during_ci_stops_before_merge():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p) and len(g.files) == len(DEFAULT_N):
            g.set_files(g.files + [FakeGh.mk_file("data_cache/official/twse_fmtqik.snapshot.2026-12-05.body.json", "added")])
    DEFAULT_N = list(gh.files)
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and not merged(gh)


def test_pr_turned_draft_during_ci_stops_before_merge():
    gh = good()
    gh.hooks.append(lambda g, m, p, f: g.pr.update(draft=True) if (m == "GET" and re.search(r"/actions/runs/\d+/jobs", p)) else None)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "pr_not_eligible" and not merged(gh)


def test_extra_commit_pushed_during_ci_stops_before_merge():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p):
            g.commits = g.commits + [make_commit(sha_of(55))]
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh)
    assert rc == 1 and not merged(gh)


# ─────────────────────────── behind → update-branch（D3） ───────────────────────────
def test_behind_live_updates_branch_once_with_expected_head_then_reruns_ci_on_new_head():
    gh = good()
    gh.behind = 3
    rc, _, _ = run_main(gh)
    assert rc == 0
    ups = [c for c in gh.calls if c[0] == "PUT" and c[1].endswith("/update-branch")]
    assert len(ups) == 1 and ups[0][2] == {"expected_head_sha": HEAD}
    assert len(gh.runs) == 1 and next(iter(gh.runs.values()))["head_sha"] == HEAD2           # CI 只在新 head 上跑
    assert len(gh.merge_puts) == 1 and gh.merge_puts[0][2]["sha"] == HEAD2


def test_update_branch_conflict_stops_without_merge_or_dispatch():
    gh = good()
    gh.behind = 2
    gh.update_branch_conflict = True
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "update_branch_failed" and not merged(gh)
    assert gh.count("POST", r"/dispatches") == 0 and gh.count("PUT", r"/update-branch") == 1


def test_still_behind_after_one_update_stops():
    gh = good()
    gh.behind = 2
    orig_put = gh._put

    def put(pth, fields):
        r = orig_put(pth, fields)
        if pth.endswith("/update-branch"):
            gh.behind = 4
        return r
    gh._put = put
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "behind_after_update" and not merged(gh)
    assert gh.count("PUT", r"/update-branch") == 1                             # 至多 1 次


def test_behind_non_live_never_pushes_a_branch_update():
    gh = good()
    gh.behind = 3
    rc, lines, _ = run_main(gh, wr_env(MERGE_LIVE="false"))
    assert rc == 0 and gh.count("PUT", r".") == 0
    assert "behind_by=3" in "\n".join(lines)


def test_base_moves_during_ci_and_branch_is_now_behind_updates_once_and_reruns():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p) and g.main_sha == MAIN:
            g.main_sha = MAIN2
            g.behind = 1
    gh.hooks.append(hook)
    rc, _, _ = run_main(gh)
    assert rc == 0 and gh.count("PUT", r"/update-branch") == 1
    assert len(gh.runs) == 2 and merged(gh) and gh.merge_puts[0][2]["sha"] == HEAD2


def test_base_moves_during_ci_non_live_is_only_recorded():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p) and g.main_sha == MAIN:
            g.main_sha = MAIN2
            g.behind = 1
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh, wr_env(MERGE_LIVE="false"))
    assert rc == 0 and gh.count("PUT", r".") == 0 and "behind_by_after_ci" in "\n".join(lines)


# ─────────────────────────── merge API 失敗：記錄、不重試 ───────────────────────────
@pytest.mark.parametrize("status,msg", [(403, "Resource not accessible by integration"), (405, "Required status check is expected"),
                                         (409, "Head branch was modified. Review and try the merge again."), (422, "Validation Failed")])
def test_merge_api_failure_is_recorded_once_with_no_retry_and_no_main_dispatch(status, msg):
    gh = good()
    gh.errors.append(("PUT", r"/merge$", GhError(status, msg)))
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "merge_failed"
    assert len(gh.merge_puts) == 1                                           # 恰一次 PUT，沒有重試
    assert any(str(status) in ln and msg in ln for ln in lines)
    assert gh.count("POST", r"/dispatches") == 1                              # 只有 PR 分支那一次，沒有合併後的 main dispatch


def test_merge_response_without_merged_true_is_not_success():
    gh = good()
    gh.merge_response = {"merged": False, "message": "no"}
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "merge_not_confirmed"


def test_main_ci_dispatch_failure_after_merge_does_not_undo_success():
    gh = good()
    def hook(g, m, p, f):
        if m == "POST" and f == {"ref": "main"}:
            raise GhError(500, "boom")
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh)
    assert rc == 0 and merged(gh) and "failed status=500" in "\n".join(lines)


def test_unexpected_gh_error_anywhere_fails_closed():
    gh = good()
    gh.errors.append(("GET", r"/pulls/7/files", GhError(502, "bad gateway")))
    rc, lines, _ = run_main(gh)
    assert rc == 1 and stopped_reason(lines) == "gh_error" and gh.writes == []


# ─────────────────────────── 負控：拿掉某道閘，場景必須由「被擋」變「合併」 ───────────────────────────
def _mutant_merges(replacements, setup, env=None) -> bool:
    mod = load_module(replacements, name="mut")
    gh = good()
    setup(gh)
    rc, _, _ = run_main(gh, env or wr_env(), mod=mod)
    return merged(gh)


def _orig_merges(setup, env=None) -> bool:
    gh = good()
    setup(gh)
    run_main(gh, env or wr_env())
    return merged(gh)


def _bad_prefix(gh: FakeGh) -> None:
    gh.set_files(gh.files + [FakeGh.mk_file("abcdefghijklmnopqrsttwse_fmtqik.json", "added")])


def _draft(gh: FakeGh) -> None:
    gh.pr["draft"] = True


def _truncated(gh: FakeGh) -> None:
    gh.changed_files_override = len(gh.files) + 5


def _files_change_during_ci(gh: FakeGh) -> None:
    gh.hooks.append(lambda g, m, p, f: g.files[0].update(sha="f" * 40) if (m == "GET" and re.search(r"/actions/runs/\d+/jobs", p)) else None)


def _human_author(gh: FakeGh) -> None:
    gh.pr["user"] = {"login": "octocat", "type": "User"}


def _slow_red(gh: FakeGh) -> None:
    gh.job_conclusions["Slow tests (AppTest, informational)"] = "failure"


def _dup_red(gh: FakeGh) -> None:
    gh.extra_jobs = [{"id": 999, "name": "ui2-browser-gate", "status": "completed", "conclusion": "failure"}]


def _skipped_gate(gh: FakeGh) -> None:
    gh.job_conclusions["ui2-browser-gate"] = "skipped"


def _wrong_event_run(gh: FakeGh) -> None:
    gh.run_overrides = {"event": "pull_request"}


def _stale_sha_run(gh: FakeGh) -> None:
    gh.run_overrides = {"head_sha": "9" * 40}


def _human_commit(gh: FakeGh) -> None:
    gh.commits = [make_commit(sha_of(1), author={"login": "octocat", "type": "User"})]


def _rename(gh: FakeGh) -> None:
    gh.files[0].update(previous_filename="data_cache/official/twse_old.json", status="added")


def _non_json(gh: FakeGh) -> None:
    gh.contents[gh.files[0]["filename"]] = b"nope"


def _oversize(gh: FakeGh) -> None:
    gh.contents[gh.files[0]["filename"]] = b"[" + b"0," * M.MAX_FILE_BYTES + b"0]"


def _fork(gh: FakeGh) -> None:
    gh.pr["head"]["repo"].update(full_name="evil/r", fork=True)


def _wrong_app(gh: FakeGh) -> None:
    gh.check_app_id["ui2-browser-gate"] = 1


def _wrong_suite(gh: FakeGh) -> None:
    gh.check_suite_override["ui2-browser-gate"] = 1


def _two_runs(gh: FakeGh) -> None:
    gh.dispatch_creates = 2


def _head_content_differs(gh: FakeGh) -> None:
    """MF-1：PR head 上的檔案不是 JSON，但 main 上同名檔案是合法 JSON；只有「在 head SHA 上讀內容」才會擋下。"""
    gh.serve_by_ref = True
    name = gh.files[0]["filename"]
    gh.contents[name] = b"<html>not json at head"
    gh.main_contents[name] = b"[]"


def _head_checks_red_main_green(gh: FakeGh) -> None:
    """MF-1：head 上的 ui2-browser-gate check-run 是 failure（job 仍回報 success）；其他 sha 的 check-runs 全綠。只有「查 head SHA 的 check-runs」才會擋下。"""
    gh.serve_by_ref = True
    gh.head_check_conclusions["ui2-browser-gate"] = "failure"


def _attempt_bumped_on_completion(gh: FakeGh) -> None:
    gh.completed_overrides = {"run_attempt": 2}


def _dup_check_run(gh: FakeGh) -> None:
    gh.extra_check_runs = [{"name": "ui2-browser-gate", "conclusion": "failure"}]


def _unlinked_evil_email(gh: FakeGh) -> None:
    gh.commits = [make_commit(sha_of(1), author=None, committer=None, name=M.BOT_NAME, email="mallory@example.com")]


def _unlinked_wrong_name(gh: FakeGh) -> None:
    gh.commits = [make_commit(sha_of(1), author=None, committer=None, name="Mallory", email=M.BOT_EMAIL_HELPER)]


MUTATIONS = [
    ("prefix gate", [("if not isinstance(p, str) or not p.startswith(PATH_PREFIX):", "if not isinstance(p, str):"),
                     ("rest = p[len(PATH_PREFIX):]", "rest = p[20:]")], _bad_prefix),
    ("draft gate", [('if pr.get("draft") is not False:', "if False:")], _draft),
    ("changed_files equality", [("if len(out) != changed_files:", "if False:")], _truncated),
    ("pre-merge re-verification", [("diff = same_pr_content(snap, post)", "diff = []")], _files_change_during_ci),
    ("PR author gate", [('if user.get("login") != BOT_LOGIN or user.get("type") != "Bot":', "if False:")], _human_author),
    ("Slow must be success", [('    "Slow tests (AppTest, informational)",\n', "")], _slow_red),
    ("exactly-one job per name", [("if len(mine) != 1:", "if len(mine) < 1:")], _dup_red),
    ("conclusion must be success", [('job.get("conclusion") != "success"', 'job.get("conclusion") in ("failure", "cancelled")'),
                                    ('or cr.get("conclusion") != "success"', 'or cr.get("conclusion") in ("failure", "cancelled")')], _skipped_gate),
    ("run event gate", [('if run.get("event") != "workflow_dispatch":', "if False:")], _wrong_event_run),
    ("run head_sha gate", [('if run.get("head_sha") != head_sha:', "if False:")], _stale_sha_run),
    ("commit author gate (D9)", [('if not _is_bot_identity(c.get("author"), a.get("name"), a.get("email")):', "if False:")], _human_commit),
    ("rename gate", [('if f.get("previous_filename") is not None:', "if False:")], _rename),
    ("json parse gate (D10)", [("json.loads(raw.decode(\"utf-8\"))", "None")], _non_json),
    ("size gate (D10)", [("size > MAX_FILE_BYTES", "size > 10 ** 12"), ("len(raw) > MAX_FILE_BYTES", "len(raw) > 10 ** 12")], _oversize),
    ("fork gate", [('hrepo.get("full_name") != ctx.repo or hrepo.get("fork") is not False', "False")], _fork),
    ("check-run app gate", [("if (cr.get(\"app\") or {}).get(\"id\") != GITHUB_ACTIONS_APP_ID:", "if False:")], _wrong_app),
    ("check-run suite binding", [('(c.get("check_suite") or {}).get("id") == suite', "True")], _wrong_suite),
    ("new-run uniqueness", [("if len(new) >= 2:", "if False:"), ("if again.keys() != new.keys():", "if False:"), ("if len(new) != 1:", "if len(new) < 1:")], _two_runs),
    ("MF-1 contents read at head (ref=main)", [("?ref={head_sha}", "?ref=main")], _head_content_differs),
    ("MF-1 contents read without ref", [("?ref={head_sha}", "")], _head_content_differs),
    ("MF-1 check-runs of the zero sha", [('f"/commits/{head_sha}/check-runs"', 'f"/commits/{\'0\' * 40}/check-runs"')], _head_checks_red_main_green),
    ("MF-1 check-runs of main", [('f"/commits/{head_sha}/check-runs"', 'f"/commits/main/check-runs"')], _head_checks_red_main_green),
    ("R5 second run verification after completion", [("_verify_run(ctx, run, head_sha)", "None")], _attempt_bumped_on_completion),
    ("R5 exactly-one check-run per name", [("if len(crs) != 1 or not isinstance(suite, int):", "if len(crs) < 1 or not isinstance(suite, int):")], _dup_check_run),
    ("R5 unlinked author email check", [("and email in BOT_EMAILS", "")], _unlinked_evil_email),
    ("R5 unlinked author name check", [("user is None and name == BOT_NAME", "user is None")], _unlinked_wrong_name),
]


@pytest.mark.parametrize("label,repl,setup", MUTATIONS, ids=[m[0] for m in MUTATIONS])
def test_negative_control_removing_the_gate_lets_the_bad_scenario_merge(label, repl, setup):
    assert _orig_merges(setup) is False, f"{label}: original must block"
    assert _mutant_merges(repl, setup) is True, f"{label}: mutant should merge (the gate was the only thing stopping it)"


def test_negative_control_put_without_sha_binding_is_detected():
    mod = load_module([('{"sha": snap["head"], "merge_method"', '{"merge_method"')])
    gh = good()
    run_main(gh, mod=mod)
    assert merged(gh) and "sha" not in gh.merge_puts[0][2]
    gh2 = good()
    run_main(gh2)
    assert gh2.merge_puts[0][2]["sha"] == HEAD


def test_negative_control_merge_method_mutation_is_detected():
    mod = load_module([('MERGE_METHOD = "squash"', 'MERGE_METHOD = "merge"')])
    gh = good()
    run_main(gh, mod=mod)
    assert gh.merge_puts[0][2]["merge_method"] == "merge" != "squash"


def test_negative_control_merge_live_constant_is_honoured_by_the_script():
    mod = load_module([('live = env.get("MERGE_LIVE") == "true"', "live = True")])
    gh = good()
    run_main(gh, wr_env(MERGE_LIVE="false"), mod=mod)
    assert merged(gh)
    gh2 = good()
    run_main(gh2, wr_env(MERGE_LIVE="false"))
    assert not merged(gh2)


def test_negative_control_dry_run_flag_is_honoured_by_the_script():
    mod = load_module([("if not ctx.live or ctx.dry_run:", "if not ctx.live:")])
    gh = good()
    run_main(gh, dispatch_env("true"), mod=mod)
    assert merged(gh)
    gh2 = good()
    run_main(gh2, dispatch_env("true"))
    assert not merged(gh2)


@pytest.mark.parametrize("label,repl,over", [
    ("trigger event", [('if env.get("WR_EVENT") != "schedule":', "if False:")], {"WR_EVENT": "push"}),
    ("trigger conclusion", [('if env.get("WR_CONCLUSION") != "success":', "if False:")], {"WR_CONCLUSION": "failure"}),
    ("trigger name", [('if env.get("WR_NAME") != PUBLISHER_NAME:', "if False:")], {"WR_NAME": "x"}),
    ("trigger path", [('if env.get("WR_PATH") not in PUBLISHER_PATHS:', "if False:")], {"WR_PATH": "x"}),
])
def test_negative_control_trigger_gates(label, repl, over):
    mod = load_module(repl)
    gh = good()
    rc, _, _ = run_main(gh, wr_env(**over), mod=mod)
    assert rc == 0 and merged(gh), label
    gh2 = good()
    assert run_main(gh2, wr_env(**over))[0] == 1 and gh2.calls == []


def test_negative_control_update_branch_limit():
    """更新後 main 又前移而仍落後：原版在第 1 次更新後停止（behind_after_update）；上限放大的突變版會再 update-branch 第 2 次。"""
    mod = load_module([("MAX_UPDATE_BRANCH = 1", "MAX_UPDATE_BRANCH = 5")])

    def build() -> FakeGh:
        gh = good()
        gh.behind = 2
        orig = gh._put

        def put(pth, fields):
            r = orig(pth, fields)
            if pth.endswith("/update-branch"):
                gh.behind = 4
            return r
        gh._put = put
        return gh
    g_orig, g_mut = build(), build()
    rc, lines, _ = run_main(g_orig)
    assert rc == 1 and stopped_reason(lines) == "behind_after_update" and g_orig.count("PUT", r"/update-branch") == 1
    run_main(g_mut, mod=mod)                                           # 不吞例外：FakeGh 對第 2 次 update 並不會 raise
    assert g_mut.count("PUT", r"/update-branch") >= 2 and not merged(g_mut)


# ─────────────────────────── drift：常數與其他檔案一致 ───────────────────────────
def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _code(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


def test_constants_are_pinned():
    assert M.MAX_FILES == 16
    assert M.MAX_FILE_BYTES == 524288
    assert M.MAX_UPDATE_BRANCH == 1
    assert M.CI_TIMEOUT_S == 45 * 60
    assert M.GITHUB_ACTIONS_APP_ID == 15368
    assert M.PATH_PREFIX == "data_cache/official/"
    assert M.MERGE_METHOD == "squash"


def test_prefix_and_branch_match_the_publisher_workflow():
    pub = _code(_read(".github/workflows/publish_official_twse_daily.yml"))
    paths = re.findall(r"--paths\s+(\S+)", pub)
    assert paths == [M.PATH_PREFIX]
    heads = re.findall(r"--head\s+(\S+)", pub)
    assert heads and set(heads) == {M.BRANCH}
    jobs = re.findall(r"--job\s+(\S+)", pub)
    assert jobs == ["official-twse"] and M.BRANCH == f"auto/data-{jobs[0]}"
    old = _code(_read(".github/workflows/update_official_twse_cache.yml"))
    assert re.findall(r"--paths\s+(\S+)", old) == [M.PATH_PREFIX]


def test_publisher_name_and_path_match_the_script():
    pub = _read(".github/workflows/publish_official_twse_daily.yml")
    name = re.match(r"name:\s*(.+)\s*$", pub.splitlines()[0]).group(1).strip().strip("\"'")
    assert name == M.PUBLISHER_NAME
    assert M.PUBLISHER_PATHS[0] == ".github/workflows/publish_official_twse_daily.yml"
    assert (ROOT / M.PUBLISHER_PATHS[0]).is_file()


def test_bot_identity_matches_the_publish_helper():
    helper = _read("scripts/publish_data_pr.py")
    assert re.search(rf'^BOT_NAME = "{re.escape(M.BOT_NAME)}"$', helper, re.M)
    assert re.search(rf'^BOT_EMAIL = "{re.escape(M.BOT_EMAIL_HELPER)}"$', helper, re.M)
    assert re.search(rf'^BASE_BRANCH = "{M.BASE_BRANCH}"$', helper, re.M)


def _pr_check_job_names() -> set[str]:
    text = _read(".github/workflows/pr-check.yml")
    matrix = re.search(r'streamlit:\s*\[([^\]]*)\]', text)
    versions = re.findall(r'"([^"]+)"', matrix.group(1))
    out: set[str] = set()
    for m in re.finditer(r'^    name:\s*"([^"]+)"', text, re.M):
        n = m.group(1)
        if "${{ matrix.streamlit }}" in n:
            out |= {n.replace("${{ matrix.streamlit }}", v) for v in versions}
        else:
            out.add(n)
    return out


def test_required_check_names_equal_the_pr_check_workflow_jobs():
    assert _pr_check_job_names() == set(M.REQUIRED_CHECKS)
    assert len(M.REQUIRED_CHECKS) == len(set(M.REQUIRED_CHECKS)) == 5
    text = _read(".github/workflows/pr-check.yml")
    assert re.search(r"^  workflow_dispatch:", text, re.M)                       # 被 dispatch 的目標確實支援 workflow_dispatch
    assert re.search(r"^    continue-on-error: true", text, re.M)                  # Slow 的資訊性政策仍在（本腳本仍要求嚴格 success）


def test_every_filename_the_producers_can_write_passes_path_ok_and_notice_does_not():
    from src.data.stock import official_cache_store as store
    from src.services import official_twse_mi5mins_cache_producer as p2
    names = [store.CACHE_FILENAME_FMTQIK, store.BODY_FILENAME_FMTQIK, store.LEDGER_FILENAME_FMTQIK,
             p2.CACHE_FILENAME_MI5MINS, p2.BODY_FILENAME_MI5MINS, p2.LEDGER_FILENAME_MI5MINS,
             p2.snapshot_filename("fmtqik", "2026-12-04"), p2.snapshot_filename("mi5mins", "2026-12-04")]
    assert len(set(names)) == 8
    for n in names:
        assert M.path_ok(M.PATH_PREFIX + n), n
    assert not M.path_ok(M.PATH_PREFIX + store.NOTICE_FILENAME)


def test_script_is_stdlib_only_and_has_no_forbidden_tokens():
    text = _read("scripts/merge_official_twse_data_pr.py")
    assert not re.search(r"^\s*(import|from)\s+(requests|src|shared|infra|streamlit|pandas)\b", text, re.M)
    for tok in ("fetch_endpoint", "pair_facts_and_ohlc", "TwseMarketDayResult", "OpenApiFetch", "parse_mi_5mins_hist", "result_from_fetch",
                "MI_5MINS_HIST", "twse_openapi_client", "twse_market_day", "official_twse_freshness", "official_twse_mi5mins_cache_producer",
                "--write", "risk-cap-writer", "environment:"):
        assert tok not in text, tok
    assert "Co-Authored-By" not in text and "session_" not in text


# ─────────────────────────── RealGh（以假 subprocess 驗證指令形狀與錯誤解析；不執行任何真實 gh） ───────────────────────────
class _Proc:
    def __init__(self, rc=0, out="", err=""):
        self.returncode, self.stdout, self.stderr = rc, out, err


def _patch_run(monkeypatch, proc=None, exc=None):
    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        if exc:
            raise exc
        return proc
    monkeypatch.setattr(M.subprocess, "run", fake_run)
    return seen


def test_realgh_builds_a_plain_gh_api_command_and_parses_json(monkeypatch):
    seen = _patch_run(monkeypatch, _Proc(0, '{"merged": true}'))
    out = M.RealGh().api("PUT", "/repos/o/r/pulls/7/merge", {"sha": HEAD, "merge_method": "squash"})
    assert out == {"merged": True}
    cmd = seen["cmd"]
    assert cmd[:4] == ["gh", "api", "-X", "PUT"] and "/repos/o/r/pulls/7/merge" in cmd
    assert cmd.count("-f") == 2 and f"sha={HEAD}" in cmd and "merge_method=squash" in cmd
    assert "--paginate" not in cmd and "--input" not in cmd and seen["kw"].get("timeout")
    assert not any(isinstance(a, str) and a.startswith("http") for a in cmd)          # 只走 gh 的 REST 路徑，不直連任何 URL


def test_realgh_empty_body_is_none_and_error_status_and_message_are_extracted(monkeypatch):
    _patch_run(monkeypatch, _Proc(0, ""))
    assert M.RealGh().api("POST", "/x", {"ref": "main"}) is None
    _patch_run(monkeypatch, _Proc(1, '{"message": "Required status check is expected."}', "gh: Required status check is expected. (HTTP 405)"))
    with pytest.raises(GhError) as ei:
        M.RealGh().api("PUT", "/x")
    assert ei.value.status == 405 and "Required status check" in ei.value.message


def test_realgh_timeout_and_garbage_are_gh_errors(monkeypatch):
    _patch_run(monkeypatch, exc=M.subprocess.TimeoutExpired("gh", 120))
    with pytest.raises(GhError) as ei:
        M.RealGh().api("GET", "/x")
    assert ei.value.status is None
    _patch_run(monkeypatch, _Proc(0, "<html>"))
    with pytest.raises(GhError):
        M.RealGh().api("GET", "/x")


def test_cli_entrypoint_rejects_a_bad_trigger_without_touching_gh_and_writes_the_step_summary(tmp_path):
    import subprocess
    import sys
    summary = tmp_path / "summary.md"
    env = {"PATH": "/nonexistent", "EVENT_NAME": "push", "GITHUB_STEP_SUMMARY": str(summary)}          # PATH 不含 gh：若真去呼叫 gh 會直接 OSError
    p = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "merge_official_twse_data_pr.py")], env=env, capture_output=True, text=True, timeout=30)
    assert p.returncode == 1 and "trigger_event_name" in p.stdout
    text = summary.read_text(encoding="utf-8")
    assert "依 DEC-231" in text and "stopped" in text


# ─────────────────────────── 修正輪（O1 QA #1199 c7452123644）：MF-1／R1／R2／R3／R6 ───────────────────────────
@pytest.mark.parametrize("repl", [
    [("?ref={head_sha}", "?ref=main")],
    [("?ref={head_sha}", "")],
    [('f"/commits/{head_sha}/check-runs"', 'f"/commits/{\'0\' * 40}/check-runs"')],
    [('f"/commits/{head_sha}/check-runs"', 'f"/commits/main/check-runs"')],
], ids=["contents-ref-main", "contents-no-ref", "check-runs-zero-sha", "check-runs-main"])
def test_mf1_strict_fake_turns_red_when_the_script_reads_anything_but_the_head(repl):
    """MF-1：FakeGh 預設嚴格——對非 head 的 ref／sha 發請求就是 AssertionError；原版 0 次，三種（四個）突變版全紅。"""
    gh = good()
    assert run_main(gh)[0] == 0 and merged(gh)
    gh2 = good()
    with pytest.raises(AssertionError):
        run_main(gh2, mod=load_module(repl, name="mut_mf1"))


def test_mf1_every_contents_and_check_runs_request_uses_the_head_sha_even_after_update_branch():
    gh = good()
    gh.behind = 2
    run_main(gh)
    assert gh.head == HEAD2
    reads = [p for m, p, _ in gh.calls if m == "GET" and ("/contents/" in p or "/check-runs" in p)]
    assert reads and all(p.endswith(f"?ref={HEAD}") or p.endswith(f"?ref={HEAD2}") or f"/commits/{HEAD2}/check-runs" in p for p in reads), reads
    assert not any("ref=main" in p for p in reads)


# R1：dry_run 下絕不 update-branch（即使 MERGE_LIVE='true'）
def test_r1_live_plus_dry_run_never_updates_the_branch_and_never_merges():
    gh = good()
    gh.behind = 3
    rc, lines, _ = run_main(gh, dispatch_env("true"))            # MERGE_LIVE=true、dry_run 輸入 true
    assert rc == 0 and not merged(gh)
    assert gh.count("PUT", r".") == 0 and "behind_by=3" in "\n".join(lines)


def test_r1_live_and_not_dry_run_still_updates_the_branch_once():
    gh = good()
    gh.behind = 3
    assert run_main(gh, dispatch_env("false"))[0] == 0
    assert gh.count("PUT", r"/update-branch") == 1 and merged(gh)


def test_r1_base_moving_during_ci_with_dry_run_is_only_recorded():
    gh = good()

    def hook(g, m, p, f):
        if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p) and g.main_sha == MAIN:
            g.main_sha = MAIN2
            g.behind = 1
    gh.hooks.append(hook)
    rc, lines, _ = run_main(gh, dispatch_env("true"))
    assert rc == 0 and gh.count("PUT", r".") == 0 and "behind_by_after_ci" in "\n".join(lines)


@pytest.mark.parametrize("label,repl", [
    ("initial update gate", [("if not can_write:", "if not ctx.live:")]),
    ("post-CI update gate", [("if can_write and updates < MAX_UPDATE_BRANCH:", "if ctx.live and updates < MAX_UPDATE_BRANCH:"),
                             ("if can_write:\n                    raise Stop", "if ctx.live:\n                    raise Stop")]),
])
def test_r1_negative_control_mutants_do_update_the_branch_under_dry_run(label, repl):
    mod = load_module(repl, name="mut_r1")
    gh = good()
    gh.behind = 3
    if label == "post-CI update gate":
        gh.behind = 0

        def hook(g, m, p, f):
            if m == "GET" and re.search(r"/actions/runs/\d+/jobs", p) and g.main_sha == MAIN:
                g.main_sha = MAIN2
                g.behind = 1
        gh.hooks.append(hook)
    run_main(gh, dispatch_env("true"), mod=mod)
    if label == "post-CI update gate":                                       # 突變版誤入「更新後重跑」分支：CI 被重新 dispatch（原版只 dispatch 1 次）
        assert gh.count("POST", r"/dispatches") >= 2, label
    else:
        assert gh.count("PUT", r"/update-branch") >= 1, label


# R2：run 列表不因累積 ≥100 筆而停擺
def test_r2_many_stale_dispatch_runs_do_not_stall_the_automation():
    gh = good()
    gh.existing_runs = [{"id": i, "head_sha": "9" * 40, "event": "workflow_dispatch", "path": M.PR_CHECK_PATH, "run_attempt": 1,
                         "head_branch": M.BRANCH, "status": "completed", "conclusion": "success", "check_suite_id": i} for i in range(1, 151)]
    rc, _, _ = run_main(gh)
    assert rc == 0 and merged(gh)
    assert gh.count("GET", r"/actions/runs/(?:[1-9]|[1-9]\d|1[0-4]\d|150)(/|$)") == 0                # 舊 run 從沒被讀


def test_r2_negative_control_the_old_hundred_run_stop_would_stall():
    mod = load_module([("if not isinstance(runs, list):", "if not isinstance(runs, list) or len(runs) >= 100:")], name="mut_r2")
    gh = good()
    gh.existing_runs = [{"id": i, "event": "workflow_dispatch"} for i in range(1, 121)]
    rc, lines, _ = run_main(gh, mod=mod)
    assert rc == 1 and stopped_reason(lines) == "runs_list_shape" and not merged(gh)


# R3：深度巢狀 JSON 的 RecursionError 要 fail closed 並寫 step summary
def test_r3_deeply_nested_json_fails_closed_and_writes_the_summary(tmp_path):
    gh = good()
    gh.contents[gh.files[0]["filename"]] = b"[" * 50000 + b"]" * 50000
    env = wr_env(GITHUB_STEP_SUMMARY=str(tmp_path / "s.md"))
    rc, lines, _ = run_main(gh, env)
    assert rc == 1 and stopped_reason(lines) == "content_not_json" and gh.writes == []
    assert "content_not_json" in (tmp_path / "s.md").read_text(encoding="utf-8")


def test_r3_negative_control_without_recursionerror_handling_the_exception_escapes():
    mod = load_module([("(UnicodeDecodeError, ValueError, RecursionError)", "(UnicodeDecodeError, ValueError)")], name="mut_r3")
    gh = good()
    gh.contents[gh.files[0]["filename"]] = b"[" * 50000 + b"]" * 50000
    with pytest.raises(RecursionError):
        run_main(gh, mod=mod)


# R6：入口預設值與逾時偵測
def test_r6_dry_run_input_defaults_to_dry_when_missing_and_the_default_flip_is_caught():
    env = dispatch_env("false")
    del env["DRY_RUN_INPUT"]
    mod = load_module([('env.get("DRY_RUN_INPUT", "true") != "false"', 'env.get("DRY_RUN_INPUT", "false") != "false"')], name="mut_r6a")
    gh = good()
    run_main(gh, dict(env), mod=mod)
    assert merged(gh)                                                         # 突變版：缺輸入就當成真跑
    gh2 = good()
    run_main(gh2, dict(env))
    assert not merged(gh2)


def test_r6_ci_timeout_mutant_is_detected_by_the_sleep_fuse_not_by_running_away():
    mod = load_module([("if ctx.clock.now() > deadline:", "if False:")], name="mut_r6b")
    gh = good()
    gh.run_polls_needed = 10 ** 9
    with pytest.raises(RunawayLoop):
        run_main(gh, mod=mod, clock=FakeClock(max_sleeps=500))              # 保險絲：500 次睡眠就中止，不靠 OOM
    gh2 = good()
    gh2.run_polls_needed = 10 ** 9
    rc, lines, clock = run_main(gh2, clock=FakeClock(max_sleeps=500))
    assert rc == 1 and stopped_reason(lines) == "ci_timeout" and len(clock.slept) < 500
