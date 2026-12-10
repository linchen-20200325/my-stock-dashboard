"""OneBrain 證據限制側車（CANDIDATE；GPT Q12 c7574516879；R7-S10-ONEBRAIN-EVIDENCE G-1）。
純函式、離線、零 production caller。欄位名／版本／失效規則＝候選，凍結前送 GPT。作者自跑，未經第二組驗證。"""
from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

from shared.decision_digest import DecisionDigest
from src.services import decision_digest_evidence_sidecar as S
from src.services.decision_digest_continuation import digest_identity
from tests.test_decision_digest_builder import act_digest, fake_row

REPO = Path(__file__).resolve().parents[1]
_MOD = "src/services/decision_digest_evidence_sidecar.py"

_D1 = act_digest([fake_row("T0", "add")])
_D2 = act_digest([fake_row("T0", "cut")])
_NONE = S.EvalBlock(S.EVALUATED_NONE)
_ITEMS = S.EvalBlock(S.EVALUATED_ITEMS, ("L1", "L2"))


def _full_note(eid="ev1", **kw):
    base = dict(evidence_id=eid, scope=S.SCOPE_REQUIRED, data_version="v1",
                counter_evidence=_NONE, limitations=_ITEMS, rights=_NONE, read_state=S.READ_STATE_READ)
    base.update(kw)
    return S.EvidenceNote(**base)


# ── 綁定／失效聯動 ───────────────────────────────────────
def test_build_binds_to_digest_identity_and_verifies():
    sc = S.build_sidecar(_D1, [_full_note()])
    assert sc.digest_id == digest_identity(_D1) and sc.schema_version == S.SIDECAR_SCHEMA_VERSION
    assert S.verify_binding(sc, _D1) is True


def test_other_digest_invalidates_binding():
    sc = S.build_sidecar(_D1, [_full_note()])
    assert _D1 != _D2 and digest_identity(_D1) != digest_identity(_D2)
    assert S.verify_binding(sc, _D2) is False


@pytest.mark.parametrize("bad_digest", [None, "x", {}, 1])
def test_verify_binding_fail_closed_on_garbage(bad_digest):
    sc = S.build_sidecar(_D1, [_full_note()])
    assert S.verify_binding(sc, bad_digest) is False


def test_verify_binding_false_for_invalid_sidecar():
    sc = S.build_sidecar(_D1, [_full_note()])
    broken = dataclasses.replace(sc, digest_id="0" * 63)
    assert S.verify_binding(broken, _D1) is False
    assert S.verify_binding("not a sidecar", _D1) is False


def test_prefix_only_digest_id_is_not_a_binding():
    sc = S.build_sidecar(_D1, [_full_note()])
    short = dataclasses.replace(sc, digest_id=sc.digest_id[:16])
    assert S.verify_binding(short, _D1) is False and S.validate_sidecar(short)


# ── 三態：空 ≠ 無 ────────────────────────────────────────
def test_empty_items_is_not_the_same_as_evaluated_none():
    assert S.EvalBlock().state == S.NOT_EVALUATED                     # 預設＝未評估，不是「沒有」
    assert S.EvalBlock(S.NOT_EVALUATED) != S.EvalBlock(S.EVALUATED_NONE)
    n = _full_note(counter_evidence=S.EvalBlock())
    sc = S.build_sidecar(_D1, [n])
    assert S.is_fully_evaluated(sc) is False                           # 反證未評估 → 不完整


@pytest.mark.parametrize("blk", [
    S.EvalBlock(S.EVALUATED_ITEMS, ()),                  # ITEMS 但空
    S.EvalBlock(S.EVALUATED_ITEMS, ("a", "a")),          # 重複
    S.EvalBlock(S.EVALUATED_ITEMS, ("a", "")),           # 空碼
    S.EvalBlock(S.EVALUATED_ITEMS, ("a", 1)),            # 非字串
    S.EvalBlock(S.EVALUATED_NONE, ("a",)),               # NONE 卻帶 items
    S.EvalBlock(S.NOT_EVALUATED, ("a",)),                # NOT_EVALUATED 卻帶 items
    S.EvalBlock("MAYBE"),                                # 非法狀態
    S.EvalBlock(S.EVALUATED_ITEMS, ["a"]),               # list 非 tuple
])
@pytest.mark.parametrize("facet", ["counter_evidence", "limitations", "rights"])
def test_invalid_blocks_rejected_on_each_facet(blk, facet):
    n = _full_note(**{facet: blk})
    with pytest.raises(ValueError):
        S.build_sidecar(_D1, [n])


# ── 欄位驗證 ─────────────────────────────────────────────
@pytest.mark.parametrize("kw", [
    {"evidence_id": ""}, {"evidence_id": "  "}, {"evidence_id": None},
    {"scope": "MAYBE"}, {"scope": None},
    {"data_version": ""}, {"data_version": "  "}, {"data_version": 1},
    {"unread_reason": ""}, {"unread_reason": 0},
    {"read_state": "MAYBE"}, {"read_state": None},
    {"read_state": S.READ_STATE_UNREAD},                                   # UNREAD 無原因
    {"read_state": S.READ_STATE_READ, "unread_reason": "not_read"},        # READ 卻帶原因
    {"read_state": S.NOT_EVALUATED, "unread_reason": "not_read"},          # 未知卻帶原因
])
def test_invalid_note_fields_rejected(kw):
    with pytest.raises(ValueError):
        S.build_sidecar(_D1, [_full_note(**kw)])


def test_duplicate_evidence_id_rejected_and_wrong_types():
    with pytest.raises(ValueError):
        S.build_sidecar(_D1, [_full_note("a"), _full_note("a")])
    with pytest.raises(ValueError):
        S.build_sidecar(_D1, ["not a note"])
    assert S.validate_sidecar(object())
    with pytest.raises(TypeError):
        S.build_sidecar("not a digest", [_full_note()])


def test_schema_version_mismatch_is_a_violation():
    sc = S.build_sidecar(_D1, [_full_note()])
    assert S.validate_sidecar(dataclasses.replace(sc, schema_version="digest_evidence_sidecar.v1"))
    assert "candidate" in S.SIDECAR_SCHEMA_VERSION                       # 版本字樣標候選（非凍結）


# ── R/O/E 只是列舉、無母集表 ──────────────────────────────
def test_scope_is_only_an_enum_and_default_is_unclassified_not_optional():
    n = S.EvidenceNote(evidence_id="x")
    assert n.scope == S.SCOPE_UNCLASSIFIED != S.SCOPE_OPTIONAL
    assert set(S.SCOPES) == {"REQUIRED", "OPTIONAL", "EXCLUDED", "UNCLASSIFIED"}
    src = (REPO / _MOD).read_text(encoding="utf-8")
    tree = ast.parse(src)
    # 本檔不得有任何「母集表」：模組級除常數／類別／函式外不得有 dict／set／list 字面量成員清單
    for n_ in tree.body:
        if isinstance(n_, (ast.Assign, ast.AnnAssign)) and "__all__" not in ast.dump(n_)[:60]:
            val = n_.value
            assert not isinstance(val, (ast.Dict, ast.Set, ast.List)), ast.dump(n_)[:80]


# ── 完整性 fail-closed ───────────────────────────────────
def test_is_fully_evaluated_true_only_when_everything_evaluated():
    assert S.is_fully_evaluated(S.build_sidecar(_D1, [_full_note("a"), _full_note("b")])) is True


@pytest.mark.parametrize("kw", [
    {"scope": S.SCOPE_UNCLASSIFIED}, {"data_version": None},
    {"read_state": S.READ_STATE_UNREAD, "unread_reason": "not_read"}, {"read_state": S.NOT_EVALUATED},
    {"counter_evidence": S.EvalBlock()}, {"limitations": S.EvalBlock()}, {"rights": S.EvalBlock()},
])
def test_is_fully_evaluated_false_on_any_gap(kw):
    assert S.is_fully_evaluated(S.build_sidecar(_D1, [_full_note("a"), _full_note("b", **kw)])) is False


def test_empty_notes_and_garbage_are_not_complete():
    assert S.is_fully_evaluated(S.build_sidecar(_D1, [])) is False        # 沒有證據 ≠ 完整
    assert S.is_fully_evaluated(None) is False
    assert S.is_fully_evaluated(S.EvidenceSidecar(digest_id="x", notes=())) is False


# ── 完整性指紋 ───────────────────────────────────────────
def test_sidecar_identity_deterministic_and_content_sensitive():
    a = S.build_sidecar(_D1, [_full_note("a"), _full_note("b")])
    b = S.build_sidecar(_D1, [_full_note("a"), _full_note("b")])
    c = S.build_sidecar(_D1, [_full_note("a"), _full_note("b", data_version="v2")])
    d = S.build_sidecar(_D2, [_full_note("a"), _full_note("b")])
    assert S.sidecar_identity(a) == S.sidecar_identity(b)
    assert len({S.sidecar_identity(x) for x in (a, c, d)}) == 3
    with pytest.raises(ValueError):
        S.sidecar_identity(S.EvidenceSidecar(digest_id="x", notes=()))


# ── 不是第二個 Digest／零 caller／純函式 ──────────────────────
def test_sidecar_carries_no_text_fact_judgement_or_confidence():
    names = {f.name for c in (S.EvalBlock, S.EvidenceNote, S.EvidenceSidecar) for f in dataclasses.fields(c)}
    assert names == {"state", "items", "evidence_id", "scope", "data_version", "counter_evidence", "limitations",
                     "rights", "read_state", "unread_reason", "digest_id", "notes", "schema_version"}
    assert not any(w in n for n in names for w in ("text", "score", "confidence", "safe", "neutral", "fact", "grade"))


def test_not_a_digest_and_does_not_touch_v1():
    assert not issubclass(S.EvidenceSidecar, DecisionDigest)
    sc = S.build_sidecar(_D1, [_full_note()])
    assert digest_identity(_D1) == sc.digest_id                          # 建側車不改 Digest


def test_module_is_pure():
    tree = ast.parse((REPO / _MOD).read_text(encoding="utf-8"))
    full = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            full |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0:
            full.add(n.module or "")
    assert full <= {"__future__", "hashlib", "json", "dataclasses", "typing",
                    "shared.decision_digest", "src.services.decision_digest_continuation"}, full
    assert not any(m.startswith(("src.data", "src.ui")) for m in full)
    attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert not ({"now", "utcnow", "today", "sleep", "session_state"} & attrs)
    assert not ({"open", "print", "input", "exec", "eval", "__import__"} & names)


def test_no_production_caller():
    """本側車只被 tests 引用（同家族檔本身除外）；注入任何 src／scripts／app 的引用即紅。"""
    names = {"decision_digest_evidence_sidecar", "build_sidecar", "EvidenceSidecar", "EvidenceNote", "EvalBlock",
             "is_fully_evaluated", "sidecar_identity"}
    hits = []
    for base in ("src", "shared", "scripts", "app.py", "app_ui2.py", "mcp_server"):
        root = REPO / base
        files = [root] if root.is_file() else sorted(root.rglob("*.py")) if root.exists() else []
        for p in files:
            rel = p.relative_to(REPO).as_posix()
            if rel == _MOD:
                continue
            try:
                tree = ast.parse(p.read_text(encoding="utf-8"))
            except (SyntaxError, UnicodeDecodeError):
                continue
            for n in ast.walk(tree):
                nm = (n.id if isinstance(n, ast.Name) else n.attr if isinstance(n, ast.Attribute)
                      else n.name.split(".")[-1] if isinstance(n, ast.alias)
                      else n.module.split(".")[-1] if isinstance(n, ast.ImportFrom) and n.module else "")
                if nm in names:
                    hits.append((rel, getattr(n, "lineno", 0)))
    assert not hits, hits


# ── D1 SF-1：漏填讀取狀態不得被讀成「已讀」 ─────────────────────────
def test_forgetting_read_state_is_never_complete():
    n = S.EvidenceNote(evidence_id="x", scope=S.SCOPE_REQUIRED, data_version="v1",
                       counter_evidence=_NONE, limitations=_NONE, rights=_NONE)      # 其餘皆齊，只漏 read_state
    assert n.read_state == S.NOT_EVALUATED
    assert S.is_fully_evaluated(S.build_sidecar(_D1, [n])) is False
    assert S.is_fully_evaluated(S.build_sidecar(_D1, [dataclasses.replace(n, read_state=S.READ_STATE_READ)])) is True


def test_notes_none_raises_valueerror_consistently():
    for bad in (None, 5):
        with pytest.raises(ValueError):
            S.build_sidecar(_D1, bad)


def test_continuation_import_is_limited_to_digest_identity():
    """側車對 continuation 只准用 digest_identity（D1 NIT）：多 import 任何別的名稱即紅。"""
    tree = ast.parse((REPO / _MOD).read_text(encoding="utf-8"))
    used = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)
            and n.module == "src.services.decision_digest_continuation" for a in n.names}
    assert used == {"digest_identity"}, used
