"""R7-ES-S4 — OneBrain／Digest 持股輸入守衛（tests-only；不改 src、不改 Digest 契約、不建 caller）。

守的不變量：**Digest 的 `holdings_rows` 只能來自 `adapt_holdings_read`（`src/services/onebrain_holdings_adapter.py`）；
任何非 ok 結局與 ok＋零列都必須是 `None`，永不是 `[]`。**

為什麼：`holdings_rows=[]` 在 `plan_action_selection` 會讓 `unkeyed_held_count` 由 None（未知）變成 0（已知），
把「不知道」偽裝成「已知沒有持股」（契約 §B1）。`HoldingsReadView.rows == ()` 直接映成 `[]` 正是這個陷阱
（未登入／讀取失敗／真的零持股三者都長成空 tuple）。

三組：
G1  行為：`adapt_holdings_read` 對全部 outcome（含 ok＋零列、ok＋未知計數、ok＋不一致）都回 None，永不回 `[]`。
G2  靜態（AST）：repo 內 production .py（排除 tests／docs 等）中，
    (a) 任何 `holdings_rows=` 關鍵字引數或 `holdings_rows` 賦值，其值不得是空容器字面值／`or []`／`if…else []`／
        `list(...)`／推導式／`.rows`（HoldingsReadView.rows）直通；
    (b) 呼叫 digest 家族入口（`assemble_digest`／`build_decision_digest`／`plan_action_selection`）的 production 檔
        必須在 `ALLOWED_HOLDINGS_CALLERS`（現況空＝0 caller），且 caller 若出現必須經 `adapt_holdings_read`＋`rows_for_digest()`。
    新 caller 出現而未同步本守衛 ⇒ 紅燈（設計：與 test_decision_digest_invariants_guard C2 同精神）。
G3  負控：把檢查器套到「`HoldingsReadView.rows==()` → `[]`」的合成違規原始碼，必須被旗標（檢查器有牙齒）；
    並示範 `[]` 與 `None` 在 builder 的語意差異（None＝未知；`[]`＝已知零持股）。

⚠️ 靜態檢查是「已知形態」的守衛，不是證明；刻意拆字、動態 import、經由中介變數多跳賦值可繞過，不在守衛範圍。
"""
from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

import pytest

import src.services.onebrain_holdings_adapter as A
from src.services.decision_digest_builder import plan_action_selection

REPO = Path(__file__).resolve().parent.parent

# ══════════════════════════════════════════════════════════════════════
# G1 行為
# ══════════════════════════════════════════════════════════════════════
_NONE_COUNTS = {n: None for n in A._COUNT_FIELDS}


def _ok(kept=(), **over):
    """乾淨 ok 快照（預設零列）；`over` 覆蓋計數。"""
    base = dict(source_row_count=len(kept), dropped_blank_ticker=0, dropped_non_numeric=0, dropped_non_finite=0,
                dropped_non_positive=0, dropped_blank_value=0, kept_blank_value_count=0, kept_non_finite_count=0,
                duplicate_ticker_count=0)
    base.update(over)
    return A.HoldingsReadSnapshot(outcome=A.OUTCOME_OK, blank_values_retained=True, kept_tickers=tuple(kept), **base)


def _non_ok(outcome):
    return A.HoldingsReadSnapshot(outcome=outcome, blank_values_retained=True)


_NON_OK_OUTCOMES = [o for o in A.ALL_OUTCOMES if o != A.OUTCOME_OK]


def _assert_never_empty_list(res):
    assert res.holdings_rows is None or (type(res.holdings_rows) is tuple and len(res.holdings_rows) > 0)
    rows = res.rows_for_digest()
    assert rows is None or (type(rows) is list and len(rows) > 0)
    assert rows != [] and res.holdings_rows != ()


def test_g1_outcome_list_is_nonempty_and_covers_every_non_ok_outcome():
    assert A.OUTCOME_OK in A.ALL_OUTCOMES and len(_NON_OK_OUTCOMES) == len(A.ALL_OUTCOMES) - 1 >= 12


@pytest.mark.parametrize("outcome", _NON_OK_OUTCOMES)
def test_g1_every_non_ok_outcome_yields_none_never_empty_list(outcome):
    res = A.adapt_holdings_read(_non_ok(outcome))
    assert res.holdings_rows is None
    assert res.rows_for_digest() is None
    assert res.reasons                      # None 一定帶原因碼
    _assert_never_empty_list(res)


def test_g1_ok_with_zero_rows_yields_none_never_empty_list():
    res = A.adapt_holdings_read(_ok(()))
    assert res.holdings_rows is None
    assert res.rows_for_digest() is None
    assert res.reasons == (A.REASON_ZERO_ROWS,)
    _assert_never_empty_list(res)


@pytest.mark.parametrize("snap,reason", [
    (A.HoldingsReadSnapshot(outcome=A.OUTCOME_OK, blank_values_retained=True, kept_tickers=None, **_NONE_COUNTS),
     A.REASON_COUNTS_UNKNOWN),
    (_ok((), source_row_count=3), A.REASON_TALLY_INCONSISTENT),          # 零保留列但來源列數 3 且沒丟列＝矛盾
    (_ok(("2330",), source_row_count=1, dropped_non_numeric=1), A.REASON_TALLY_INCONSISTENT),
])
def test_g1_ok_but_unknown_or_inconsistent_yields_none(snap, reason):
    res = A.adapt_holdings_read(snap)
    assert res.holdings_rows is None and res.rows_for_digest() is None
    assert reason in res.reasons
    _assert_never_empty_list(res)


def test_g1_only_clean_nonzero_ok_yields_rows_and_never_empty():
    res = A.adapt_holdings_read(_ok(("2330", "0050")))
    assert [r["ticker"] for r in res.rows_for_digest()] == ["2330", "0050"]
    _assert_never_empty_list(res)


def test_g1_result_type_rejects_empty_tuple_and_empty_list_directly():
    for bad in ((), []):
        with pytest.raises(ValueError):
            A.HoldingsAdapterResult(holdings_rows=bad, reasons=(A.REASON_ZERO_ROWS,))


# ══════════════════════════════════════════════════════════════════════
# G2 / G3 靜態檢查器
# ══════════════════════════════════════════════════════════════════════
DIGEST_ENTRYPOINTS = frozenset({"assemble_digest", "build_decision_digest", "plan_action_selection"})
#: Stage F 之外，新增任何 production caller 都必須先加進這裡並附核准依據（現況：0 caller）。
ALLOWED_HOLDINGS_CALLERS: frozenset = frozenset()
#: digest 家族／adapter 自身：只做 `holdings_rows` 傳遞或建構，仍受「不得合成空容器」檢查，但免「必須經 adapter」檢查。
FAMILY_AND_ADAPTER = frozenset({
    "src/services/decision_digest_builder.py", "src/services/decision_digest_assembly.py",
    "src/services/decision_digest_summary.py", "src/services/onebrain_holdings_adapter.py",
})
_SKIP_TOP = frozenset({"tests", "docs", "venv"})


def _is_empty_container(n: ast.AST) -> bool:
    if isinstance(n, (ast.List, ast.Tuple, ast.Set)) and not n.elts:
        return True
    if isinstance(n, ast.Dict) and not n.keys:
        return True
    return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("list", "tuple") and not n.args


def _is_passthrough_name(n: ast.AST) -> bool:
    return isinstance(n, ast.Name) and n.id == "holdings_rows"


def _bad_holdings_value(v: ast.AST) -> str | None:
    """`holdings_rows` 的值若是『合成／直通』形態回傳原因，否則 None。允許：None、純名稱 `holdings_rows`（傳遞）、
    含 `rows_for_digest()` 呼叫、或 `.holdings_rows` 屬性（adapter 結果）。"""
    if isinstance(v, ast.Constant) and v.value is None:
        return None
    if _is_passthrough_name(v):
        return None
    for n in ast.walk(v):
        if _is_empty_container(n):
            return "empty_container_literal"          # 涵蓋 `[]`、`x or []`、`a if c else []`、`list()`
        if isinstance(n, (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
            return "comprehension_synthesized"
        if isinstance(n, ast.Attribute) and n.attr == "rows":
            return "view_rows_direct"                   # HoldingsReadView.rows 直通
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("list", "tuple"):
            return "list_tuple_wrap"
    if isinstance(v, (ast.List, ast.Tuple)):
        return "literal_rows"
    ok = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "rows_for_digest"
             for n in ast.walk(v)) or any(isinstance(n, ast.Attribute) and n.attr == "holdings_rows"
                                          for n in ast.walk(v))
    return None if ok else "not_from_adapter"


def check_source(src: str, rel: str) -> list:
    """回傳違規清單 [(rel, lineno, reason)]；`rel` 用來決定是否為 digest 家族／adapter。"""
    tree = ast.parse(src)
    hits: list = []
    family = rel in FAMILY_AND_ADAPTER
    calls_entry = False
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            fn = n.func
            name = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else None
            if name in DIGEST_ENTRYPOINTS:
                calls_entry = True
            for kw in n.keywords:
                if kw.arg == "holdings_rows":
                    why = _bad_holdings_value(kw.value)
                    if why and not (family and why == "not_from_adapter"):
                        hits.append((rel, kw.value.lineno, why))
        elif isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            tgts = n.targets if isinstance(n, ast.Assign) else [n.target]
            if any(isinstance(t, ast.Name) and t.id == "holdings_rows" for t in tgts):
                why = _bad_holdings_value(n.value)
                if why and not (family and why == "not_from_adapter"):
                    hits.append((rel, n.lineno, why))
    if calls_entry and not family:
        uses_adapter = ("adapt_holdings_read" in src and "rows_for_digest" in src)
        if rel not in ALLOWED_HOLDINGS_CALLERS:
            hits.append((rel, 0, "unlisted_digest_caller"))
        elif not uses_adapter:
            hits.append((rel, 0, "caller_bypasses_adapter"))
    return hits


def _iter_prod_py(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        base = Path(dirpath).relative_to(root).parts
        dirnames[:] = [d for d in dirnames if not (d.startswith(".") or d in ("__pycache__", "node_modules")
                                                    or (not base and d in _SKIP_TOP))]
        for fn in filenames:
            if fn.endswith(".py"):
                yield Path(dirpath) / fn


def scan_repo(root: Path) -> list:
    hits: list = []
    for p in _iter_prod_py(root):
        rel = p.relative_to(root).as_posix()
        try:
            src = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "holdings_rows" not in src and not any(e in src for e in DIGEST_ENTRYPOINTS):
            continue
        try:
            hits += check_source(src, rel)
        except SyntaxError:
            continue
    return hits


def test_g2_production_tree_has_no_synthesized_or_view_rows_holdings_input():
    hits = scan_repo(REPO)
    assert hits == [], ("production 程式碼的 holdings_rows 只能來自 adapt_holdings_read(...).rows_for_digest()；"
                        "不得把 HoldingsReadView.rows 直通或把空／None 映成 []。若為核准的新 caller，同步更新本守衛。命中："
                        + repr(hits))


def test_g2_allowlist_is_empty_and_adapter_is_the_only_holdings_input_source():
    assert ALLOWED_HOLDINGS_CALLERS == frozenset()
    assert (REPO / "src/services/onebrain_holdings_adapter.py").is_file()
    # 家族檔自身的 holdings_rows 傳遞也必須乾淨（掃描已含；此處獨立斷言以免被 early-skip 影響）
    for rel in sorted(FAMILY_AND_ADAPTER):
        p = REPO / rel
        if p.is_file():
            assert check_source(p.read_text(encoding="utf-8"), rel) == [], rel


# ── G3 負控與牙齒 ──────────────────────────────────────────────────────
_OFFENDING = {
    "view_rows_to_empty_list": (
        "def f(view, ts):\n"
        "    rows = [] if not view.rows else [{'ticker': r.ticker, 'held': True} for r in view.rows]\n"
        "    return build_decision_digest(generated_at=ts, holdings_rows=rows)\n"),
    "kwarg_empty_list": "x = assemble_digest(generated_at=t, holdings_rows=[])\n",
    "kwarg_or_empty": "x = build_decision_digest(generated_at=t, holdings_rows=view.rows or [])\n",
    "kwarg_view_rows_direct": "x = build_decision_digest(generated_at=t, holdings_rows=view.rows)\n",
    "kwarg_ifexp_empty": "x = plan_action_selection(holdings_rows=(rows if rows else []))\n",
    "kwarg_comprehension": "x = build_decision_digest(generated_at=t, holdings_rows=[{'ticker': r} for r in v])\n",
    "assign_empty": "holdings_rows = []\n",
    "assign_view_rows_list": "holdings_rows = list(view.rows)\n",
    "bypass_adapter_unknown_source": "x = build_decision_digest(generated_at=t, holdings_rows=get_rows())\n",
}


@pytest.mark.parametrize("name", sorted(_OFFENDING))
def test_g3_negative_control_checker_flags_each_offending_snippet(name):
    hits = check_source(_OFFENDING[name], "src/services/new_caller.py")
    assert hits, f"檢查器漏掉違規形態：{name}"


def test_g3_negative_control_view_rows_empty_tuple_to_empty_list_is_flagged_by_repo_scan(tmp_path):
    """把 `HoldingsReadView.rows==()` → `[]` 的映射放進一個假 production 檔，整個 repo 掃描器必須轉紅。"""
    (tmp_path / "src" / "services").mkdir(parents=True)
    (tmp_path / "src" / "services" / "digest_feed.py").write_text(_OFFENDING["view_rows_to_empty_list"], encoding="utf-8")
    hits = scan_repo(tmp_path)
    assert hits and any(h[2] in ("empty_container_literal", "unlisted_digest_caller") for h in hits)


def test_g3_clean_adapter_path_is_not_flagged_when_caller_is_allowlisted(monkeypatch):
    clean = ("from src.services.onebrain_holdings_adapter import adapt_holdings_read\n"
             "def f(snap, ts):\n"
             "    res = adapt_holdings_read(snap)\n"
             "    return build_decision_digest(generated_at=ts, holdings_rows=res.rows_for_digest())\n")
    assert [h[2] for h in check_source(clean, "src/services/new_caller.py")] == ["unlisted_digest_caller"]
    monkeypatch.setattr(sys.modules[__name__], "ALLOWED_HOLDINGS_CALLERS", frozenset({"src/services/new_caller.py"}))
    assert check_source(clean, "src/services/new_caller.py") == []


def test_g3_empty_list_is_known_zero_while_none_is_unknown_in_the_builder():
    """為什麼 `[]` 是陷阱：同一個空輸入，None＝未知（unkeyed_held_count None），`[]`＝已知零持股（0）。"""
    unknown = plan_action_selection(holdings_rows=None)
    known_zero = plan_action_selection(holdings_rows=[])
    assert unknown.unkeyed_held_count is None
    assert known_zero.unkeyed_held_count == 0
    # adapter 對零列給 None ⇒ 走「未知」那一支，而不是「已知零」
    res = A.adapt_holdings_read(_ok(()))
    assert plan_action_selection(holdings_rows=res.rows_for_digest()).unkeyed_held_count is None
