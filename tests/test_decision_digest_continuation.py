"""OneBrain 行動截斷追溯＋接續游標（GPT Q12 c7574516879）。純函式、離線、零 production caller。
作者自跑，未經第二組驗證。"""
from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

from shared.decision_digest import MAX_ACTIONS, SCHEMA_VERSION, DecisionDigest, HoldingKey
from src.services import decision_digest_continuation as C
from src.services.decision_digest_builder import ActionSelectionPlan, plan_action_selection
from tests.test_decision_digest_builder import STATION_STAMP, act_digest, fake_row, holdings_for, keys_for

REPO = Path(__file__).resolve().parents[1]
_CODES = ["add", "pause_add", "add", "take_profit_force", "cut", "take_profit_partial"]
_ROWS = [fake_row(f"T{i}", c) for i, c in enumerate(_CODES)]


def _plan(rows):
    t = [r["代號"] for r in rows]
    return plan_action_selection(station_rows=rows, station_stamp=STATION_STAMP, holdings_rows=holdings_for(*t),
                                 holding_keys=keys_for(*t))


def _pair(rows=_ROWS):
    return _plan(rows), act_digest(rows)


# ── 基本：被截 ID 可回查 ──────────────────────────────────
def test_omitted_ids_are_the_tail_of_the_full_ordered_set():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    assert t.total == 6 and t.shown == MAX_ACTIONS == 3 and len(t.omitted) == 3
    assert [(o.index, o.key, o.branch_code) for o in t.omitted] == [
        (i, k, c) for i, (k, c, _x) in enumerate(plan.ordered) if i >= 3]
    shown = {(it.target.symbol) for it in d.actions.items}
    assert shown.isdisjoint({o.key.symbol for o in t.omitted})              # 展示＋被截 = 全集、不重疊
    assert shown | {o.key.symbol for o in t.omitted} == {r["代號"] for r in _ROWS}


@pytest.mark.parametrize("n", [1, 3])
def test_no_truncation_when_candidates_fit(n):
    plan, d = _pair(_ROWS[:n])
    t = C.build_truncation_trace(plan, d)
    assert t.omitted == () and t.cursor is None and t.total == t.shown == n


def test_unevaluated_plan_returns_none_not_empty_universe():
    plan = plan_action_selection()
    assert plan.evaluated is False
    assert C.build_truncation_trace(plan, act_digest(_ROWS)) is None


def test_plan_from_other_inputs_is_rejected():
    other = _plan([fake_row(f"X{i}", "cut") for i in range(5)])
    with pytest.raises(ValueError):
        C.build_truncation_trace(other, act_digest(_ROWS))


def test_type_errors():
    with pytest.raises(TypeError):
        C.build_truncation_trace("plan", act_digest(_ROWS))                  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        C.digest_identity({"a": 1})                                          # type: ignore[arg-type]


# ── 身份／完整性／失效聯動 ────────────────────────────────
def test_digest_identity_is_deterministic_and_changes_with_any_change():
    plan, d = _pair()
    a, b = C.digest_identity(d), C.digest_identity(act_digest(_ROWS))
    assert a == b and len(a) == 64
    changed = act_digest(_ROWS, generated_at=d.generated_at.replace(minute=1))
    assert C.digest_identity(changed) != a


def test_verify_binding_fails_after_digest_change():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    assert C.verify_binding(t, d)
    assert not C.verify_binding(t, act_digest(_ROWS, generated_at=d.generated_at.replace(minute=1)))


# ── 游標 ───────────────────────────────────────────────────
def test_cursor_walks_all_omitted_exactly_once_for_any_page_size():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    for size in (1, 2, 3, 10):
        cur, got = t.cursor, []
        for _guard in range(20):                                            # 防突變造成無窮迴圈
            if cur is None:
                break
            batch, cur = C.next_omitted(t, d, cur, size)
            got += list(batch)
        assert cur is None
        assert got == list(t.omitted), size


def test_cursor_is_reentrant_and_deterministic():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    assert C.next_omitted(t, d, t.cursor, 2) == C.next_omitted(t, d, t.cursor, 2)
    assert t.cursor == C.build_truncation_trace(plan, d).cursor


@pytest.mark.parametrize("bad", [None, 3, "", "abc", "x:y", "a:b:c", "0000000000000000:3", "{}:-1", "{}:99", "{}:३"])
def test_bad_cursor_is_rejected(bad):
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    cur = bad.replace("{}", t.digest_id[:16]) if isinstance(bad, str) else bad
    with pytest.raises(ValueError):
        C.next_omitted(t, d, cur, 2)


@pytest.mark.parametrize("size", [0, -1, True, 1.5, "2", None])
def test_bad_page_size_rejected(size):
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    with pytest.raises(ValueError):
        C.next_omitted(t, d, t.cursor, size)


def test_cursor_index_below_shown_is_rejected_pinned_boundary():
    """游標序位 < shown（已在 Digest 上顯示的項）→ 拒收（語意：游標只指向被截部分）。"""
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    for idx in (0, t.shown - 1):
        with pytest.raises(ValueError):
            C.next_omitted(t, d, f"{t.digest_id[:16]}:{idx}", 2)
    batch, _ = C.next_omitted(t, d, f"{t.digest_id[:16]}:{t.shown}", 2)  # 邊界 idx==shown 合法
    assert batch and batch[0].index == t.shown


def test_prefix_only_match_is_not_enough_binding():
    """負控：cursor 前綴相符、但 trace 的完整 digest_id 與 digest 不符 → 拒收。"""
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    forged = dataclasses.replace(t, digest_id=t.digest_id[:16] + "0" * (len(t.digest_id) - 16))
    with pytest.raises(ValueError):
        C.next_omitted(forged, d, f"{forged.digest_id[:16]}:{t.shown}", 2)


def test_digest_identity_is_independent_of_dict_key_order(monkeypatch):
    plan, d = _pair()
    base = C.digest_identity(d)
    orig = type(d).to_dict
    monkeypatch.setattr(type(d), "to_dict", lambda self: dict(reversed(list(orig(self).items()))), raising=False)
    assert C.digest_identity(d) == base


def test_cursor_from_old_digest_rejected_after_change():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    d2 = act_digest(_ROWS, generated_at=d.generated_at.replace(minute=1))
    with pytest.raises(ValueError):
        C.next_omitted(t, d2, t.cursor, 2)


# ── 不是第二個 Digest；凍結面不動 ──────────────────────────
def test_trace_holds_only_identity_not_text_or_facts():
    plan, d = _pair()
    t = C.build_truncation_trace(plan, d)
    assert {f.name for f in dataclasses.fields(C.TruncationTrace)} == {"digest_id", "total", "shown", "omitted", "cursor"}
    assert {f.name for f in dataclasses.fields(C.OmittedAction)} == {"index", "key", "branch_code"}
    assert all(type(o.key) is HoldingKey for o in t.omitted)
    blob = repr(t)
    assert not any(x[2] in blob for x in plan.ordered)                       # 無原樣行動文字


def test_builder_output_and_frozen_surface_unchanged():
    plan, d = _pair()
    before = d.to_dict()
    C.build_truncation_trace(plan, d)
    assert d.to_dict() == before                                             # 唯讀、不改 Digest
    assert SCHEMA_VERSION == "decision_digest.v1" and MAX_ACTIONS == 3
    assert isinstance(d, DecisionDigest) and ActionSelectionPlan.__dataclass_params__.frozen


# ── 零 production caller／純度（AST）─────────────────────────
_MOD = "src/services/decision_digest_continuation.py"


def _files():
    for r in ("src", "shared", "scripts", "mcp_server"):
        yield from (REPO / r).rglob("*.py")
    for f in ("app.py", "app_ui2.py"):
        if (REPO / f).exists():
            yield REPO / f


_SIDECAR_ALLOWED = {"decision_digest_continuation", "digest_identity"}


def test_no_production_caller():
    names = {"decision_digest_continuation", "build_truncation_trace", "next_omitted", "verify_binding",
             "digest_identity", "TruncationTrace", "OmittedAction"}
    hits = []
    for p in _files():
        rel = p.relative_to(REPO).as_posix()
        if rel == _MOD:
            continue
        _sidecar = rel == "src/services/decision_digest_evidence_sidecar.py"   # 同家族、零 production caller 的側車
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            nm = (n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute)
                  else n.name.split(".")[-1] if isinstance(n, ast.alias)
                  else n.module.split(".")[-1] if isinstance(n, ast.ImportFrom) and n.module else "")
            if nm in names and not (_sidecar and nm in _SIDECAR_ALLOWED):   # 側車只放行 digest_identity（及其模組名）
                hits.append((rel, getattr(n, "lineno", 0)))
    assert not hits, hits


def test_module_is_pure():
    tree = ast.parse((REPO / _MOD).read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0:
            mods.add((n.module or "").split(".")[0])
    # 模組級（完整 dotted 名）允許名單：注入 `from src.data…`／`src.ui…` 須紅（無 I/O、無 UI）
    full = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            full |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0:
            full.add(n.module or "")
    assert full <= {"__future__", "hashlib", "json", "dataclasses", "typing",
                    "shared.decision_digest", "src.services.decision_digest_builder"}, full
    assert not any(m.startswith(("src.data", "src.ui")) for m in full)
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not ({"now", "utcnow", "today", "sleep", "session_state"} & attrs)
    assert not ({"open", "print", "input", "exec", "eval", "__import__"} & names)
