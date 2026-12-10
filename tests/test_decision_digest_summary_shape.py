"""G-4 摘要形狀驗證器（CANDIDATE）— 原裁示逐項映射＋負控。純離線、零網路。

原裁示：R7 §6 L56「最多五項、每項1–2句（候選、非硬上限；不覆寫更嚴文字契約）」；
GPT Q12 c7574516879「摘要依R7最多五項每項1–2句與更嚴已核文字契約，字元計數按原契約不自定」；
Lens 契約 L103「字數以 len() 計（含全形符號與 emoji 各計 1）；正式口徑待 Copy／設計 Gate」。
"""
from __future__ import annotations

import ast
import dataclasses
from pathlib import Path

import pytest

from src.services import decision_digest_summary_shape as M
from src.services.decision_digest_summary_shape import (
    COUNT_LEN, COUNT_PLAIN, EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE, R7_MAX_ITEMS, R7_MAX_SENTENCES_PER_ITEM, ShapeResult,
    count_chars, validate_summary_shape as V,
)

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src/services/decision_digest_summary_shape.py"


def codes(r: ShapeResult) -> list:
    return [v.code for v in r.violations]


# ── R7 §6：五項／每項 1–2 句 ─────────────────────────────────────────
def test_r7_candidates_are_5_and_2():
    assert (R7_MAX_ITEMS, R7_MAX_SENTENCES_PER_ITEM) == (5, 2)


def test_five_items_two_sentences_ok_and_boundaries():
    five = tuple(("甲。", "乙。") for _ in range(5))
    assert V(five).ok
    assert codes(V(five + (("丙。",),))) == [M.TOO_MANY_ITEMS]
    assert codes(V((("甲。", "乙。", "丙。"),))) == [M.TOO_MANY_SENTENCES]
    assert V((("甲。",),)).ok


def test_empty_and_wrong_container_fail_closed():
    assert codes(V(())) == [M.EMPTY_SUMMARY]
    assert codes(V((()))) == [M.EMPTY_SUMMARY]
    assert codes(V(((),))) == [M.EMPTY_ITEM]
    for bad in (None, "一句。", {"a": 1}, 5, (x for x in ())):
        assert codes(V(bad)) == [M.NOT_SEQUENCE]
    assert codes(V(("一句。",))) == [M.ITEM_NOT_SEQUENCE]       # 單一 str 當一項＝拒收（防多句塞一串）
    assert codes(V(((1,), (None,)))) == [M.SENTENCE_NOT_STR] * 2


def test_list_inputs_accepted_and_not_mutated():
    s = [["甲。", "乙。"]]
    assert V(s).ok and s == [["甲。", "乙。"]]


# ── 候選非硬上限：參數可放寬或收緊（S4）─────────────────────────────
def test_limits_are_injectable_both_ways_and_candidate_is_default():
    assert codes(V((("甲。",), ("乙。",)), max_items=1)) == [M.TOO_MANY_ITEMS]
    assert codes(V((("甲。", "乙。"),), max_sentences_per_item=1)) == [M.TOO_MANY_SENTENCES]
    six = tuple(("甲。",) for _ in range(6))
    assert V(six, max_items=6).ok                                   # 可放寬（正式契約注入）；不永久禁止
    assert V((("甲。", "乙。", "丙。"),), max_sentences_per_item=3).ok
    for kw in ({"max_items": 0}, {"max_items": True}, {"max_sentences_per_item": 0}, {"max_sentences_per_item": 1.5},
               {"max_chars_per_sentence": 0}, {"max_chars_per_sentence": True},
               {"max_chars_per_sentence": 3.5}, {"count_mode": "grapheme"}):
        with pytest.raises(ValueError):
            V((("甲。",),), **kw)


def test_candidate_exceeded_is_separated_from_structural_violations():
    r = V(tuple(("甲。",) for _ in range(6)))
    assert not r.ok and r.structure_ok and r.structural_violations == ()
    assert [v.code for v in r.candidate_exceeded] == [M.TOO_MANY_ITEMS]
    r2 = V((("甲。乙",),))
    assert not r2.structure_ok and [v.code for v in r2.structural_violations] == [M.SENTENCE_MULTI]
    r3 = V((("字" * 40 + "。",),), max_chars_per_sentence=32)
    assert r3.structure_ok and [v.code for v in r3.candidate_exceeded] == [M.SENTENCE_TOO_LONG]


def test_validator_never_truncates_nor_mentions_max_actions_or_applies_32_by_default():
    import ast
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert "MAX_ACTIONS" not in names
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "validate_summary_shape")
    used = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert "EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE" not in used        # 32 只供 UI 外露層接線 PR，不是預設
    s = (("甲。", "乙。"),) * 3
    before = repr(s)
    V(s)
    assert repr(s) == before                                         # 只檢查、不改輸入


# ── 句內容 ─────────────────────────────────────────────────────────
@pytest.mark.parametrize("s", ["", "   ", "　"])
def test_blank_sentence(s):
    assert codes(V(((s,),))) == [M.SENTENCE_EMPTY]


@pytest.mark.parametrize("s", ["甲\n乙", "甲​乙", "甲‍乙", "甲 乙", "甲\x00乙", "甲乙"])
def test_forbidden_chars(s):
    assert codes(V(((s,),))) == [M.SENTENCE_FORBIDDEN_CHAR]


@pytest.mark.parametrize("s", ["甲。乙", "甲！乙", "甲？乙", "甲!乙", "甲?乙", "a. b", "甲。乙。丙。"])
def test_multi_sentence_smuggling_rejected(s):
    assert codes(V(((s,),))) == [M.SENTENCE_MULTI]


@pytest.mark.parametrize("s", ["甲。", "甲！！", "甲？！", "甲?!", "甲...", "甲……", "值 3.5 與 v1.2", "甲；乙", "甲", "end."])
def test_single_sentence_forms_allowed(s):
    assert V(((s,),)).ok, s


# ── 字元計數口徑（不自定；既有文字）──────────────────────────────────
def test_count_len_matches_lens_contract_L103():
    assert count_chars("台股 A1") == 5          # 台,股,空白,A,1（半形空白也算）
    assert count_chars("🙂") == 1 and count_chars("ＡＢ１２") == 4   # 全形與 emoji 各計 1
    assert count_chars("❤️") == 2          # 已知限制：VS16 過計＝偏嚴


def test_count_plain_matches_gate_plain_definition():
    t = "<b>台 股</b>**A　1**"
    assert count_chars(t, COUNT_PLAIN) == 4       # 去標籤、**、全部空白（含全形空白）
    assert count_chars(t, COUNT_PLAIN) <= count_chars(t, COUNT_LEN)


def test_count_chars_rejects_bad_input():
    with pytest.raises(ValueError):
        count_chars(None)                          # type: ignore[arg-type]
    with pytest.raises(ValueError):
        count_chars("a", "bogus")


def test_char_limit_off_by_default_and_not_fully_checked():
    r = V((("字" * 10_000 + "。",),))
    assert r.ok and not r.char_limit_defined and not r.fully_checked    # 未提供上限＝長度未核，不得當通過


def test_char_limit_boundary_and_fully_checked():
    assert V((("字" * 31 + "。",),), max_chars_per_sentence=32).fully_checked
    assert codes(V((("字" * 32 + "。",),), max_chars_per_sentence=32)) == [M.SENTENCE_TOO_LONG]
    assert V((("字" * 32 + "。",),), max_chars_per_sentence=33).ok


def test_plain_mode_is_looser_than_len():
    s = ("字" * 30 + "　　　。",)                   # len=34、plain=31
    assert codes(V((s,), max_chars_per_sentence=32)) == [M.SENTENCE_TOO_LONG]
    assert V((s,), max_chars_per_sentence=32, count_mode=COUNT_PLAIN).ok


def test_exposed_layer_constant_32_pass_33_fail_under_a8_plain_count():
    """AI2 裁（#1664）：A8 外露層 1 句 ≤32；計數沿 A8 既有實作（COUNT_PLAIN）。32 過、33 不過。"""
    assert EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE == 32
    kw = dict(max_chars_per_sentence=EXPOSED_LAYER_MAX_CHARS_PER_SENTENCE, count_mode=COUNT_PLAIN)
    assert V((("字" * 32,),), **kw).fully_checked
    assert codes(V((("字" * 33,),), **kw)) == [M.SENTENCE_TOO_LONG]
    assert V((("字" * 30 + " 　。",),), **kw).ok                     # 空白不計：A8 口徑
    assert V((("字" * 32,),)).char_limit_defined is False             # 預設仍不內建上限


def test_counts_reported_per_sentence_and_violations_located():
    r = V((("甲。", "乙乙。"), ("丙。", 5)))
    assert r.counts == ((2, 3), (2, None))
    assert [(v.code, v.item_index, v.sentence_index) for v in r.violations] == [(M.SENTENCE_NOT_STR, 1, 1)]


def test_result_is_frozen_and_versioned():
    r = V((("甲。",),))
    assert r.schema_version == M.SHAPE_SCHEMA_VERSION
    with pytest.raises(dataclasses.FrozenInstanceError):
        r.ok = False                                # type: ignore[misc]


def test_all_reason_codes_reachable_and_listed():
    seen = set()
    for case in [(), None, ("x",), ((),), (("a。b",),), (((1,),)), ((" ",),), (("a\nb",),), (("a","b","c"),)]:
        try:
            seen |= set(codes(V(case)))
        except ValueError:
            pass
    seen |= set(codes(V(tuple((("x",),) * 6))))
    seen |= set(codes(V((("x" * 40,),), max_chars_per_sentence=5)))
    assert seen == set(M.REASON_CODES)


# ── 與 MAX_ACTIONS／其他契約的獨立性、純度、零 caller ───────────────
def test_independent_of_max_actions_and_digest():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
            {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names <= {"__future__", "re", "unicodedata", "dataclasses", "typing"}, names
    idents = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    assert "MAX_ACTIONS" not in idents


def test_no_io_or_network_calls():
    src = SRC.read_text(encoding="utf-8")
    for bad in ("open(", "requests", "socket", "subprocess", "os.environ", "datetime", "random", "print("):
        assert bad not in src, bad


def test_no_production_caller_import_in_repo():
    needle = "decision_digest_summary_shape"
    hits = []
    for p in REPO.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith(("tests/", ".git/")) or "/." in rel or p == SRC:
            continue
        if needle in p.read_text(encoding="utf-8", errors="ignore"):
            hits.append(rel)
    assert hits == []
