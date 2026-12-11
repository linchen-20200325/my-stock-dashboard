"""Q13 AUD-C17 C3：離線隔離名單（manifest＋純函式）——規格、負控、突變、隔離、無 consumer。"""
from __future__ import annotations

import ast
import copy
import json
import re
import sys
import types
from pathlib import Path

import pytest

from shared import c17_quarantine as q

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "shared" / "c17_quarantine.py"
MAN = REPO / "shared" / "c17_quarantine_manifest.json"
REASON = "未核：異號症狀＋_find_col 子字串誤配機制＋取數版本早於 #1591 修補"
REL = "AUD-C17-REFETCH 完成並以修後值取代該季快照後移除；不回補舊 cohort"
EXPECT = {
    ("1599", "115Q2"): "MOPS:t163sb04:otc:Y115S02 fetched 2026-09-18T10:36Z",
    ("1776", "114Q2"): "MOPS:t163sb04:sii:Y114S02 fetched 2026-07-05T02:32Z",
    ("2401", "114Q2"): "MOPS:t163sb04:sii:Y114S02 fetched 2026-07-05T02:32Z",
    ("8050", "114Q2"): "MOPS:t163sb04:otc:Y114S02 fetched 2026-07-05T02:32Z",
}


def _entry(**kw):
    e = {"stock_id": "9999", "season": "115Q2", "reason": "r", "data_version": "d", "release_condition": "c"}
    e.update(kw)
    return e


def _cand(sid, *seasons):
    return {"stock_id": sid, "seasons": tuple(seasons)}


# ── manifest 內容 ──
def test_manifest_is_exactly_the_four_g1_a_class_rows():
    m = q.load_manifest()
    assert {(e["stock_id"], e["season"]) for e in m} == set(EXPECT)
    assert len(m) == 4
    for e in m:
        assert e["reason"] == REASON and e["release_condition"] == REL
        assert e["data_version"] == EXPECT[(e["stock_id"], e["season"])]


def test_manifest_header_states_population_caveat_and_no_backfill():
    c = json.loads(MAN.read_text(encoding="utf-8"))["_comment"]
    assert q.POPULATION_CAVEAT in c and "不回補舊 cohort" in c and "下一 cohort 凍結不可判" in c


# ── 載入驗證：缺一即 raise ──
@pytest.mark.parametrize("key", q.REQUIRED_ENTRY_KEYS)
def test_missing_required_key_raises(key):
    e = _entry()
    del e[key]
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": [e]})


@pytest.mark.parametrize("key", q.REQUIRED_ENTRY_KEYS)
@pytest.mark.parametrize("bad", ["", "   ", None, 0, ["x"]])
def test_empty_or_wrong_type_value_raises(key, bad):
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": [_entry(**{key: bad})]})


def test_bad_season_format_duplicates_and_unknown_keys_raise():
    for bad in ("115q2", "115Q5", "15Q2", "2026Q2", "115Q2 "):
        with pytest.raises(q.ManifestError):
            q.validate_manifest({"entries": [_entry(season=bad)]})
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": [_entry(), _entry()]})
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": [_entry(extra="x")]})
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": [], "wat": 1})
    with pytest.raises(q.ManifestError):
        q.validate_manifest([])
    with pytest.raises(q.ManifestError):
        q.validate_manifest({"entries": "x"})


def test_load_manifest_raises_on_file_missing_field(tmp_path):
    d = json.loads(MAN.read_text(encoding="utf-8"))
    del d["entries"][2]["release_condition"]
    p = tmp_path / "m.json"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(q.ManifestError):
        q.load_manifest(p)


# ── 純函式行為 ──
M = q.load_manifest()


def test_blocks_only_manifest_pair_keeps_order_no_backfill():
    cands = [_cand("1101", "115Q2"), _cand("1599", "115Q2"), _cand("2330", "115Q2"), _cand("1776", "114Q2", "115Q2")]
    r = q.apply_quarantine(cands, M, requested_n=4)
    assert [c["stock_id"] for c in r.kept] == ["1101", "2330"]               # 保序、無遞補
    assert [(x.stock_id, x.season) for x in r.excluded] == [("1599", "115Q2"), ("1776", "114Q2")]
    assert (r.requested_n, r.actual_n, r.ok) == (4, 2, True)
    assert "requested_n=4 actual_n=2" in r.note and REASON in r.note and q.POPULATION_CAVEAT in r.note


def test_negative_control_same_stock_other_season_not_blocked():
    r = q.apply_quarantine([_cand("1599", "114Q2"), _cand("1776", "115Q2"), _cand("8050", "115Q2")], M, requested_n=3)
    assert r.actual_n == 3 and r.excluded == ()


def test_negative_control_sign_mismatch_stock_not_in_manifest_not_blocked():
    # 「異號」不是本模組可見的屬性；不在 manifest 的任何股號一律不擋
    r = q.apply_quarantine([_cand("2330", "115Q2", "114Q2"), _cand("0050", "115Q2")], M, requested_n=2)
    assert r.actual_n == 2 and r.excluded == ()


def test_stock_id_is_stripped_and_only_exact_pair_matches():
    r = q.apply_quarantine([{"stock_id": " 1599 ", "seasons": ["115Q2"]}, _cand("15990", "115Q2"), _cand("1599", "114Q2")], M, requested_n=3)
    assert [x.stock_id for x in r.excluded] == ["1599"] and r.actual_n == 2


def test_empty_candidates_is_not_success():
    r = q.apply_quarantine([], M, requested_n=20)
    assert (r.actual_n, r.ok) == (0, False) and "無樣本" in r.note and r.kept == ()


def test_all_blocked_is_not_success():
    r = q.apply_quarantine([_cand("1599", "115Q2"), _cand("8050", "114Q2")], M, requested_n=2)
    assert (r.actual_n, r.ok, len(r.excluded)) == (0, False, 2) and "無樣本" in r.note


def test_empty_manifest_is_noop_passthrough():
    cands = [_cand("1599", "115Q2"), _cand("2330", "115Q2")]
    r = q.apply_quarantine(cands, (), requested_n=2)
    assert list(r.kept) == cands and r.excluded == () and r.ok
    assert q.apply_quarantine(cands, q.validate_manifest({"entries": []}), requested_n=2).actual_n == 2


def test_inputs_not_mutated_and_result_immutable():
    cands = [_cand("1599", "115Q2"), _cand("2330", "115Q2")]
    snap = copy.deepcopy(cands)
    r = q.apply_quarantine(cands, M, requested_n=2)
    assert cands == snap
    with pytest.raises(Exception):
        r.actual_n = 9  # type: ignore[misc]


# ── 候選形狀 fail-closed（G1 退修 1）──
BAD_CANDS = [
    ({"seasons": ("115Q2",)}, "missing stock_id"),
    ({"stock_id": None, "seasons": ("115Q2",)}, "None stock_id"),
    ({"stock_id": "  ", "seasons": ("115Q2",)}, "blank stock_id"),
    ({"stock_id": "1599.TW", "seasons": ("115Q2",)}, "dot suffix"),
    ({"stock_id": "1599.TWO", "seasons": ("115Q2",)}, "dot suffix otc"),
    ({"stock_id": "1599", "seasons": "115Q2"}, "seasons is str"),
    ({"stock_id": "1599", "seasons": None}, "seasons None"),
    ({"stock_id": "1599"}, "seasons missing"),
    ({"stock_id": "1599", "seasons": iter(["115Q2"])}, "seasons iterator"),
    ({"stock_id": "1599", "seasons": {"115Q2": 1}}, "seasons dict"),
    ({"stock_id": "1599", "seasons": []}, "seasons empty list"),
    ({"stock_id": "1599", "seasons": ()}, "seasons empty tuple"),
    ({"stock_id": "1599", "seasons": set()}, "seasons empty set"),
    ({"stock_id": "1599", "seasons": frozenset()}, "seasons empty frozenset"),
    ({"stock_id": "1599", "seasons": ("115q2",)}, "bad element case"),
    ({"stock_id": "1599", "seasons": ("115Q5",)}, "bad element quarter"),
    ({"stock_id": "1599", "seasons": ("2026Q2",)}, "bad element year"),
    ({"stock_id": "1599", "seasons": (115,)}, "non-str element"),
    ({"stock_id": "1599", "seasons": (None,)}, "None element"),
    ("1599", "candidate not a mapping"),
]


@pytest.mark.parametrize("bad,_why", BAD_CANDS, ids=[w for _, w in BAD_CANDS])
@pytest.mark.parametrize("manifest", [M, ()], ids=["manifest", "empty-manifest"])
def test_bad_candidate_shape_raises_even_with_empty_manifest(bad, _why, manifest):
    with pytest.raises(ValueError):
        q.apply_quarantine([_cand("2330", "115Q2"), bad], manifest, requested_n=2)


@pytest.mark.parametrize("seasons", [["115Q2"], ("115Q2",), {"115Q2"}, frozenset({"115Q2"})])
def test_allowed_collection_types_and_empty_seasons(seasons):
    assert q.apply_quarantine([{"stock_id": "2330", "seasons": seasons}], M, requested_n=1).actual_n == 1


def test_non_str_stock_id_coerced_per_existing_rule():
    m = q.validate_manifest({"entries": [_entry(stock_id="1599")]})
    r = q.apply_quarantine([{"stock_id": 1599, "seasons": ("115Q2",)}], m, requested_n=1)
    assert r.actual_n == 0 and r.excluded[0].stock_id == "1599"


def test_contract_only_current_season_does_not_block_prior_year_row():
    """契約（caller 責任，接入批強制）：seasons 須含本期＋去年同季；只帶本期時 114Q2 名單列不擋（本模組不推測）。"""
    cur_only = q.apply_quarantine([_cand("1776", "115Q2")], M, requested_n=1)
    both = q.apply_quarantine([_cand("1776", "115Q2", "114Q2")], M, requested_n=1)
    assert cur_only.actual_n == 1 and both.actual_n == 0
    assert "本期＋去年同季" in SRC.read_text(encoding="utf-8")


def test_mutation_relaxed_shape_check_is_detected():
    mod = _mut("if \"seasons\" not in c or not isinstance(c[\"seasons\"], _SEASONS_TYPES):", "if False:")
    # 突變後 dict（非允許集合型別）不再 raise ⇒ 上方形狀測試會紅
    r = mod.apply_quarantine([{"stock_id": "1599", "seasons": {"115Q2": 1}}], (), requested_n=1)
    assert r.actual_n == 1


def test_mutation_empty_seasons_check_removed_is_detected():
    mod = _mut("    if not seasons:\n        raise ValueError", "    if False:\n        raise ValueError")
    assert mod.apply_quarantine([{"stock_id": "1599", "seasons": []}], (), requested_n=1).actual_n == 1


def test_mutation_dot_check_removed_is_detected():
    mod = _mut('if "." in sid:', "if False:")
    assert mod.apply_quarantine([{"stock_id": "1599.TW", "seasons": ("115Q2",)}], (), requested_n=1).actual_n == 1


# ── 突變 ──
def _mut(old, new):
    code = SRC.read_text(encoding="utf-8")
    assert code.count(old) == 1, old
    name = "shared._c17_mut"
    mod = types.ModuleType(name)
    mod.__file__ = str(SRC)
    sys.modules[name] = mod
    try:
        exec(compile(code.replace(old, new), "mut", "exec"), mod.__dict__)
    finally:
        sys.modules.pop(name, None)
    return mod


def test_mutation_match_by_stock_id_only_is_detected():
    mod = _mut("        for s in seasons:\n            if (sid, s) in pairs:", '        for s in ("115Q2", "114Q2"):\n            if (sid, s) in pairs:')   # 忽略候選自身季別＝只比股號
    r = mod.apply_quarantine([_cand("1599", "114Q2")], M, requested_n=1)
    assert r.actual_n == 0          # 突變後同檔不同季被誤擋 ⇒ 負控測試會紅


def test_mutation_missing_reason_check_is_detected():
    mod = _mut("if not isinstance(v, str) or not v.strip():", "if False:")
    e = _entry()
    del e["reason"]
    mod.validate_manifest({"entries": [e]})          # 突變後不再 raise ⇒ 缺欄測試會紅


def test_mutation_all_blocked_reported_ok_is_detected():
    mod = _mut("n > 0, note)", "True, note)")
    assert mod.apply_quarantine([], M, requested_n=1).ok is True      # 空集合被誤報成功


def test_mutation_backfill_is_detected():
    # 若有人把「不遞補」改成保留被擋者的位置占位，kept 長度會變
    mod = _mut("            excluded.append(Exclusion(sid, hit, pairs[(sid, hit)]))",
               "            excluded.append(Exclusion(sid, hit, pairs[(sid, hit)]))\n            kept.append(c)")
    assert mod.apply_quarantine([_cand("1599", "115Q2")], M, requested_n=1).actual_n == 1


# ── 隔離／無 consumer ──
def test_ast_isolation_no_network_io_or_upper_layers():
    tree = ast.parse(SRC.read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    assert not (mods & {"streamlit", "src", "app", "app_ui2", "requests", "urllib", "httpx", "subprocess", "pandas",
                        "gspread", "socket", "os"}), mods
    # apply_quarantine 路徑無 IO：函式體不得出現 open／read_text／Path
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "apply_quarantine")
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(fn) if isinstance(n, ast.Attribute)}
    assert not (names & {"open", "read_text", "Path", "json"}), names


def test_no_consumer_imports_module_or_manifest():
    pat = re.compile(r"c17_quarantine")
    hits = []
    for p in REPO.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if rel.startswith((".git/", "node_modules/")) or rel in ("shared/c17_quarantine.py", "tests/test_c17_quarantine.py", "scripts/update_forward_test_freeze.py", "tests/test_c17_freeze_wiring.py", "tests/test_c17_wiring_revert_chain.py", "tests/test_c17_manifest_v2.py", "tests/test_c17_manifest_revert_chain.py"):
            continue
        if pat.search(p.read_text(encoding="utf-8", errors="ignore")):
            hits.append(rel)
    assert hits == [], hits
    # 接入批（AUD-C17 C3 wiring）：唯一 consumer＝cron 腳本，且預設關（見 tests/test_c17_freeze_wiring.py）
    wf = REPO / ".github" / "workflows"
    if wf.is_dir():
        assert not [p.name for p in wf.glob("*") if "c17_quarantine" in p.read_text(encoding="utf-8", errors="ignore")]
