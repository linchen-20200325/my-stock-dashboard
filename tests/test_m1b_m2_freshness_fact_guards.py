"""tests/test_m1b_m2_freshness_fact_guards.py — 資料月／新鮮度事實層（M5 S1）的結構守衛與突變測試。

守衛本身要有牙：每個守衛都有「毒藥版／假 caller」負控，證明被違反時會紅。
合成 parquet 一律在 tmp_path 即時建構；產品碼不含任何具體日期或數量字面值。
"""
from __future__ import annotations

import ast
import dataclasses
import datetime as dt
import json
import pathlib
import re
import sys
import types

import pandas as pd
import pytest

import src.data.macro.macro_cache_reader as R
from shared.staleness import EMPTY_FETCH_MARKER
from src.services import m1b_m2_freshness_fact_service as S

_REPO = pathlib.Path(__file__).resolve().parents[1]
_SVC_PATH = pathlib.Path(S.__file__)
_SRC = _SVC_PATH.read_text(encoding="utf-8")
_CBC = "CBC:PXWeb:EF15M01:daily_avg_level[test fixture]"
_TODAY = "2026-12-03"
_META = {"name": "finmind_m1m2", "last_updated": "2026-09-01", "row_count": 3,
         "last_error": EMPTY_FETCH_MARKER, "fetch_outcome": "NO_NEW_DATA", "fetch_evidence": "evidence-x"}


# ═════════════ 夾具 ═════════════
def _build(d: pathlib.Path, *, dates=("2026-07-01", "2026-08-01", "2026-09-01"), sources=None, m1b=None, m2=None,
           gap=None, drop=(), order=None, meta=_META):
    d.mkdir(parents=True, exist_ok=True)
    n = len(dates)
    cols = {
        "date": list(dates),
        "m1b": list(m1b) if m1b is not None else [30_000_000 + i for i in range(n)],
        "m2": list(m2) if m2 is not None else [70_000_000 + i for i in range(n)],
        "m1b_m2_gap": list(gap) if gap is not None else [-0.1 * i for i in range(n)],
        "source": list(sources) if sources is not None else [_CBC] * n,
        "fetched_at": ["2026-10-01T00:00:00+00:00"] * n,
    }
    for c in drop:
        cols.pop(c)
    df = pd.DataFrame(cols)
    if order is not None:
        df = df.iloc[list(order)].reset_index(drop=True)
    df.to_parquet(d / "finmind_m1m2.parquet")
    if meta is not None:
        (d / "metadata.json").write_text(json.dumps({"datasets": {"finmind_m1m2": meta}}), encoding="utf-8")
    return d


def _sig(mod, d, today=_TODAY):
    f = mod.evaluate_freshness_fact(today=today, cache_dir=d)
    return tuple(getattr(f, x.name) for x in dataclasses.fields(f))


def _scan_text(src: str) -> list:
    """守衛用純函式：原始碼（含註解、docstring、字串）中的禁用字眼命中清單（不分大小寫）。"""
    # 白名單（逐字、窮舉）：兩個 dataset／指標 token；回傳型別名；內建例外名（呼叫端程式錯誤用）
    t = src
    for ok in ("m1b_m2", "finmind_m1m2", "M1b2FreshnessFact", "ValueError"):
        t = t.replace(ok, "")
    low = t.lower()
    banned = ("m1b", "m2", "gap", "yoy", "total", "grade", "value", "level", "score", "regime",
              "fetched_at", "published_at", "periods_behind", "overdue")
    return [w for w in banned if w in low]


# ═════════════ (c) import AST 白名單 ═════════════
_ALLOWED_IMPORTS = {"__future__", "dataclasses", "datetime", "pathlib", "typing", "pandas",
                    "shared.staleness", "shared.macro_compute", "src.data.macro.macro_cache_reader"}


def _imports(tree):
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                yield a.name
        elif isinstance(n, ast.ImportFrom):
            yield ("." * n.level) + (n.module or "")


def test_imports_are_exactly_whitelisted_ast():
    mods = set(_imports(ast.parse(_SRC)))
    assert mods <= _ALLOWED_IMPORTS, mods - _ALLOWED_IMPORTS
    assert "src.data.macro.macro_cache_reader" in mods            # 新鮮度判定只走 L1 canonical


def _code_without_docstrings() -> str:
    """去掉註解（ast.unparse 本來就不含）與 docstring 後的程式碼文字（供「名稱引用」類守衛用）。"""
    tree = ast.parse(_SRC)
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            b = n.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) \
                    and isinstance(b[0].value.value, str):
                n.body = b[1:] or [ast.Pass()]
    return ast.unparse(tree)


def test_no_legacy_chain_or_ui_names_in_source():
    # 不得以名稱引用舊鏈／畫面／連網模組（barrel 的 eager 載入是既有事實，不可避免，故看原始碼而非 sys.modules）
    code = _code_without_docstrings()
    for needle in ("tw_macro", "macro_snapshot", "macro_alert", "macro_core", "leading_indicators",
                   "streamlit", "session_state", "requests", "urllib", "socket", "load_parquet_safe",
                   "m1b_m2_info", "st.cache", "lru_cache", "to_parquet", "write_text", "write_bytes", "open("):
        assert needle not in code, f"服務不得出現 {needle}"


def test_only_l1_staleness_entry_points_are_imported_from_reader():
    t = ast.parse(_SRC)
    names = {a.name for n in ast.walk(t) if isinstance(n, ast.ImportFrom)
             and n.module == "src.data.macro.macro_cache_reader" for a in n.names}
    assert names == {"compute_cache_staleness", "read_cache_metadata"}


# ═════════════ (d) 禁識別字／禁詞／無使用者可見字串／無字面值 ═════════════
def test_no_banned_words_anywhere_in_source_text():
    assert _scan_text(_SRC) == []


def test_ast_names_attrs_args_and_string_constants_are_clean():
    tree = ast.parse(_SRC)
    for n in ast.walk(tree):
        bits = []
        if isinstance(n, ast.Name):
            bits.append(n.id)
        elif isinstance(n, ast.Attribute):
            bits.append(n.attr)
        elif isinstance(n, ast.arg):
            bits.append(n.arg)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            bits.append(n.name)
        elif isinstance(n, ast.Constant) and isinstance(n.value, str):
            bits.append(n.value)
        for b in bits:
            assert _scan_text(b) == [], f"禁用字眼出現在 {type(n).__name__}：{b!r}"


def test_no_user_visible_text_cjk_only_in_docstrings_or_raise_messages():
    tree = ast.parse(_SRC)
    doc_ids = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            b = getattr(n, "body", [])
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) \
                    and isinstance(b[0].value.value, str):
                doc_ids.add(id(b[0].value))
    raise_ids = {id(c) for n in ast.walk(tree) if isinstance(n, ast.Raise) for c in ast.walk(n)
                 if isinstance(c, ast.Constant)}
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc_ids | raise_ids:
            assert not re.search(r"[一-鿿]", n.value), f"非 docstring／raise 的字串含中文（疑似使用者文案）：{n.value!r}"


def test_no_concrete_dates_or_quantities_in_product_code():
    tree = ast.parse(_SRC)
    for n in ast.walk(tree):
        if isinstance(n, ast.Constant):
            if isinstance(n.value, str):
                assert not re.search(r"\d{4}[-/]\d{1,2}", n.value), f"產品碼含具體日期字面值：{n.value!r}"
            elif isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
                assert n.value in (0, 1, 2, 7, 10), f"產品碼含非結構性數字字面值：{n.value!r}"
    assert not re.search(r"\b20\d\d\b", _SRC)


def test_scan_text_has_teeth():
    assert _scan_text("x = df['m1b']") == ["m1b"]
    assert "m2" in _scan_text("m2 = 1")
    assert _scan_text("the_value = 3") == ["value"]
    assert _scan_text("periods_behind = 1") == ["periods_behind"]
    assert _scan_text("fetched_at = 1") == ["fetched_at"]
    assert _scan_text('_DATASET = "finmind_m1m2"; I = "m1b_m2"; raise ValueError("x")') == []


# ═════════════ (e) 反向 import 守衛（範圍守衛）═════════════
_NEEDLES = ("m1b_m2_freshness_fact_service", "M1b2FreshnessFact", "get_m1b_m2_freshness_fact",
            "evaluate_freshness_fact")
_SCAN_GLOBS = ("src/**/*.py", "shared/**/*.py", "scripts/**/*.py", "app.py", "app_ui2.py")


def _referrers(root: pathlib.Path) -> list:
    out = []
    for pat in _SCAN_GLOBS:
        for p in root.glob(pat):
            if not p.is_file() or p.name == "m1b_m2_freshness_fact_service.py":
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            if any(n in text for n in _NEEDLES):
                out.append(str(p.relative_to(root)))
    return sorted(set(out))


def test_scope_guard_service_has_no_caller_anywhere():
    """S1 未接線：全 repo（src shared scripts app*.py）除本服務外 0 引用。
    ⚠️ S2 接線時，本守衛必須改寫為「只准指定 real_feed 引用」，不是直接刪除。"""
    assert _referrers(_REPO) == []
    assert (_REPO / "src/services/ui2/real_feed.py").is_file()


@pytest.mark.parametrize("rel", ("src/ui2/views/x.py", "src/services/ui2/real_feed.py", "src/ui/tabs/x.py",
                                 "src/data/macro/x.py", "shared/x.py", "scripts/x.py", "app.py", "app_ui2.py"))
@pytest.mark.parametrize("line", ("from src.services.m1b_m2_freshness_fact_service import get_m1b_m2_freshness_fact\n",
                                  "from src.services import m1b_m2_freshness_fact_service as M\n",
                                  "x: M1b2FreshnessFact\n"))
def test_scope_guard_has_teeth_fake_caller_turns_it_red(tmp_path, rel, line):
    assert _referrers(tmp_path) == []
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(line, encoding="utf-8")
    assert _referrers(tmp_path) == [rel]


def test_scope_guard_does_not_count_the_service_itself(tmp_path):
    p = tmp_path / "src/services/m1b_m2_freshness_fact_service.py"
    p.parent.mkdir(parents=True)
    p.write_text("class M1b2FreshnessFact: ...\n", encoding="utf-8")
    assert _referrers(tmp_path) == []


# ═════════════ (f) 投影間諜 ═════════════
def _install_spy(monkeypatch, target_module):
    calls: list = []
    real = pd.read_parquet

    def _rp(*a, **k):
        calls.append({"api": "pandas.read_parquet", "columns": k.get("columns", "<unset>"), "extra_pos": a[1:]})
        return real(*a, **k)
    monkeypatch.setattr(pd, "read_parquet", _rp)
    try:
        import pyarrow.parquet as pq
        real_rt = pq.read_table

        def _rt(*a, **k):
            calls.append({"api": "pyarrow.read_table", "columns": k.get("columns", "<unset>"), "extra_pos": a[1:]})
            return real_rt(*a, **k)
        monkeypatch.setattr(pq, "read_table", _rt)
    except Exception:        # noqa: BLE001 — 沒 pyarrow 就只測 pandas 層（NV 於報告）
        pass
    l1: list = []
    real_l1 = target_module.compute_cache_staleness

    def _l1(*a, **k):
        l1.append(k.get("df", "<unset>"))
        return real_l1(*a, **k)
    monkeypatch.setattr(target_module, "compute_cache_staleness", _l1)
    safe: list = []
    monkeypatch.setattr(R, "load_parquet_safe", lambda *a, **k: safe.append(1) or None)
    return calls, l1, safe


def _projection_violations(calls, l1, safe) -> list:
    bad = []
    for c in calls:
        cols = c["columns"]
        if cols == "<unset>" or cols is None:
            bad.append(("全欄讀", c))
        elif not set(cols) <= {"date", "source"}:
            bad.append(("投影超出日期／來源欄", c))
        if c["extra_pos"]:
            bad.append(("位置參數夾帶", c))
    if any(d is None or (isinstance(d, str) and d == "<unset>") for d in l1):
        bad.append(("L1 df 為 None／未傳", l1))
    if safe:
        bad.append(("呼叫了 load_parquet_safe", safe))
    return bad


def _scenarios(tmp_path):
    ok = _build(tmp_path / "ok")
    nosrc = _build(tmp_path / "nosrc", drop=("source",))
    nometa = _build(tmp_path / "nometa", meta=None)
    corrupt = tmp_path / "corrupt"
    corrupt.mkdir()
    (corrupt / "finmind_m1m2.parquet").write_bytes(b"\x00junk" * 50)
    empty = tmp_path / "empty"
    empty.mkdir()
    nodate = _build(tmp_path / "nodate", drop=("date",))
    return [ok, nosrc, nometa, corrupt, empty, nodate]


def test_projection_spy_real_service_clean(tmp_path, monkeypatch):
    dirs = _scenarios(tmp_path)
    calls, l1, safe = _install_spy(monkeypatch, S)
    for d in dirs:
        S.evaluate_freshness_fact(today=_TODAY, cache_dir=d)
    assert calls, "間諜沒有觀察到任何讀檔（守衛失效）"
    assert any(c["columns"] == ["date", "source"] for c in calls)
    assert len(l1) == len(dirs) and all(isinstance(x, pd.DataFrame) for x in l1)     # 每次呼叫 L1 都帶非 None 資料框
    assert _projection_violations(calls, l1, safe) == []


def test_projection_spy_missing_file_makes_no_read_but_still_calls_l1_with_frame(tmp_path, monkeypatch):
    calls, l1, safe = _install_spy(monkeypatch, S)
    S.evaluate_freshness_fact(today=_TODAY, cache_dir=tmp_path / "nothing")
    assert calls == [] and len(l1) == 1 and isinstance(l1[0], pd.DataFrame) and list(l1[0].columns) == ["date"]
    assert safe == []


# ═════════════ 毒藥版服務（證明守衛有牙）═════════════
def _poison_module(monkeypatch, *, full_read=True, value_dependent=True):
    text = _SRC
    if full_read:
        a = '_df = pd.read_parquet(path, columns=["date", "source"])'
        assert text.count(a) == 1
        text = text.replace(a, '_df = pd.read_parquet(path)')
    if value_dependent:
        b = "    _latest = max(_good)\n"
        assert text.count(b) == 1
        text = text.replace(b, '    _latest = max(_good) if str(_df["m1b"].tolist()[0]) != "nan" else min(_good)\n')
    name = "poison_m1b_m2_freshness_service"
    mod = types.ModuleType(name)
    mod.__file__ = "<poison>"
    monkeypatch.setitem(sys.modules, name, mod)
    exec(compile(text, "<poison>", "exec"), mod.__dict__)        # noqa: S102 — 僅測試內毒藥版
    return mod, text


def test_poison_service_is_caught_by_every_guard(tmp_path, monkeypatch):
    mod, text = _poison_module(monkeypatch)
    # 1) 禁字守衛會紅
    assert "m1b" in _scan_text(text)
    # 2) 投影間諜會紅（全欄讀）
    d = _build(tmp_path / "p")
    calls, l1, safe = _install_spy(monkeypatch, mod)
    mod.evaluate_freshness_fact(today=_TODAY, cache_dir=d)
    assert _projection_violations(calls, l1, safe) != []
    # 3) 突變比對會紅（數值改 NaN → Fact 改變）
    base = _build(tmp_path / "base")
    mut = _build(tmp_path / "mut", m1b=[float("nan"), 1.0, 2.0])
    assert _sig(mod, base) != _sig(mod, mut)
    # 對照：真服務同樣突變 → 逐欄相同
    assert _sig(S, base) == _sig(S, mut)


def test_poison_without_patch_is_identical_to_real_service(tmp_path, monkeypatch):
    # 負控：兩個 patch 都不套 → 行為與真服務一致（證明毒藥版的差異全來自 patch，而非 exec 載入方式）
    mod, _ = _poison_module(monkeypatch, full_read=False, value_dependent=False)
    d = _build(tmp_path / "x")
    assert _sig(mod, d) == _sig(S, d)


# ═════════════ (g) 突變：數值欄任意改動 → Fact 逐欄相同 ═════════════
_NUMERIC_MUTATIONS = {
    "m1b_pos_inf": dict(m1b=[float("inf")] * 3),
    "m1b_neg_inf": dict(m1b=[float("-inf")] * 3),
    "m1b_nan": dict(m1b=[float("nan")] * 3),
    "m2_nan": dict(m2=[float("nan")] * 3),
    "m1b_huge": dict(m1b=[1e300, 1e300, 1e300]),
    "m2_huge": dict(m2=[1e300] * 3),
    "m1b_negative": dict(m1b=[-5, -6, -7]),
    "m2_zero": dict(m2=[0, 0, 0]),
    "m1b_strings": dict(m1b=["a", "b", "c"]),
    "m2_strings": dict(m2=["x", "y", "z"]),
    "gap_nan_inf": dict(gap=[float("nan"), float("inf"), float("-inf")]),
    "gap_strings": dict(gap=["p", "q", "r"]),
    "drop_numeric_cols": dict(drop=("m1b", "m2", "m1b_m2_gap")),
    "drop_fetched_at": dict(drop=("fetched_at",)),
    "shuffled_rows": dict(order=[2, 0, 1]),
    "swap_m1b_m2": dict(m1b=[70_000_000, 70_000_001, 70_000_002], m2=[30_000_000, 30_000_001, 30_000_002]),
    "all_numeric_poison": dict(m1b=[float("nan")] * 3, m2=[float("inf")] * 3, gap=[float("-inf")] * 3),
}


@pytest.mark.parametrize("name", sorted(_NUMERIC_MUTATIONS))
@pytest.mark.parametrize("today", ["2026-11-27", "2026-12-03", "2026-12-05"])
def test_numeric_column_mutation_leaves_fact_unchanged(tmp_path, name, today):
    base = _build(tmp_path / "base")
    mut = _build(tmp_path / "mut", **_NUMERIC_MUTATIONS[name])
    assert _sig(S, mut, today) == _sig(S, base, today)


def test_fact_changes_when_it_should(tmp_path):
    base = _build(tmp_path / "base")
    sb = _sig(S, base)
    # 最新資料日改變 → 資料月改變
    assert _sig(S, _build(tmp_path / "d", dates=("2026-06-01", "2026-07-01", "2026-08-01"))) != sb
    # 來源改為空白／他源 → 狀態改變
    assert _sig(S, _build(tmp_path / "s1", sources=[_CBC, _CBC, ""])) != sb
    assert _sig(S, _build(tmp_path / "s2", sources=[_CBC, _CBC, "other:x"])) != sb
    # metadata 的 fetch_outcome／last_error 改變 → 上游狀態改變
    m1 = dict(_META, fetch_outcome="UNDETERMINED")
    m2 = dict(_META, last_error="ConnectionError: x")
    m3 = dict(_META, last_error=None, fetch_outcome=None)
    assert _sig(S, _build(tmp_path / "m1", meta=m1)) != sb
    assert _sig(S, _build(tmp_path / "m2", meta=m2)) != sb
    assert _sig(S, _build(tmp_path / "m3", meta=m3)) != sb
    assert len({_sig(S, _build(tmp_path / f"mm{i}", meta=m)) for i, m in enumerate((m1, m2, m3, _META))}) == 4
    # today 跨 12-05 → 狀態改變
    assert _sig(S, base, "2026-12-04") != _sig(S, base, "2026-12-05")
    assert _sig(S, base, "2026-12-04")[0] == "in_rule" and _sig(S, base, "2026-12-05")[0] == "stale"


def test_metadata_numeric_noise_does_not_change_fact(tmp_path):
    # metadata 內的 last_updated／row_count 不進 Fact
    base = _build(tmp_path / "a")
    other = _build(tmp_path / "b", meta=dict(_META, last_updated="1999-01-01", row_count=-1))
    assert _sig(S, base) == _sig(S, other)


# ═════════════ QA 修正輪：無可變全域狀態／memo 守衛 ═════════════
_READONLY_TABLES = {"_REASON_STATE", "_REASON_SOURCE_KIND"}          # 僅此兩張查表允許 dict 字面值（只讀）
_MUTATOR_METHODS = {"append", "extend", "insert", "remove", "pop", "popitem", "clear", "update", "setdefault",
                    "add", "discard", "sort", "reverse", "__setitem__", "__delitem__"}


def _global_state_violations(src: str) -> list:
    """純函式守衛：模組層不得有可變全域狀態、global／nonlocal、快取裝飾器、可變預設參數、對模組層名稱的就地修改。"""
    tree = ast.parse(src)
    bad: list = []
    top_names: set = set()
    for n in tree.body:
        if isinstance(n, (ast.Assign, ast.AnnAssign)):
            tgts = n.targets if isinstance(n, ast.Assign) else [n.target]
            for t in tgts:
                if isinstance(t, ast.Name):
                    top_names.add(t.id)
                    v = n.value
                    if isinstance(v, (ast.Constant, ast.Attribute)):
                        continue
                    if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "frozenset":
                        continue
                    if isinstance(v, ast.Dict) and t.id in _READONLY_TABLES:
                        continue
                    bad.append(f"模組層可變／非常數指派：{t.id} = {ast.unparse(v)[:60]}")
                else:
                    bad.append("模組層非名稱指派目標")
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            top_names.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                top_names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
            pass
        else:
            bad.append(f"模組層出現非宣告敘述：{type(n).__name__}")
    for n in ast.walk(tree):
        if isinstance(n, (ast.Global, ast.Nonlocal)):
            bad.append(f"{type(n).__name__} 宣告：{n.names}")
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            for dec in n.decorator_list:
                if ast.unparse(dec) != "dataclass(frozen=True)":
                    bad.append(f"不允許的裝飾器：{ast.unparse(dec)}")
        if isinstance(n, ast.FunctionDef):
            for dflt in list(n.args.defaults) + [d for d in n.args.kw_defaults if d is not None]:
                if isinstance(dflt, (ast.List, ast.Dict, ast.Set, ast.Call)):
                    bad.append(f"可變預設參數：{n.name}")
        if isinstance(n, (ast.Subscript,)) and isinstance(n.ctx, (ast.Store, ast.Del)):
            base = n.value
            while isinstance(base, (ast.Subscript, ast.Attribute)):
                base = base.value
            if isinstance(base, ast.Name) and base.id in top_names:
                bad.append(f"對模組層名稱的下標寫入：{base.id}")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in _MUTATOR_METHODS:
            base = n.func.value
            while isinstance(base, (ast.Subscript, ast.Attribute)):
                base = base.value
            if isinstance(base, ast.Name) and base.id in top_names:
                bad.append(f"對模組層名稱呼叫就地修改方法：{base.id}.{n.func.attr}")
    return bad


def test_service_has_no_mutable_module_state_memo_or_global_ast():
    assert _global_state_violations(_SRC) == []


_ENTRY_DEF = "def evaluate_freshness_fact(*, today, cache_dir) -> M1b2FreshnessFact:"


def _mutant_text(kind: str) -> str:
    """存活突變 M54（模組層 memo）、M57（全域記住上次 state）的程式碼文字。"""
    assert _SRC.count(_ENTRY_DEF) == 1
    text = _SRC.replace(_ENTRY_DEF, "def _inner_evaluate(*, today, cache_dir) -> M1b2FreshnessFact:")
    if kind == "memo":
        text += ('\n_MEMO = {}\n\n\ndef evaluate_freshness_fact(*, today, cache_dir):\n'
                 '    k = str(cache_dir)\n    if k not in _MEMO:\n'
                 '        _MEMO[k] = _inner_evaluate(today=today, cache_dir=cache_dir)\n    return _MEMO[k]\n')
    elif kind == "last_state":
        text += ('\n_LAST = None\n\n\ndef evaluate_freshness_fact(*, today, cache_dir):\n'
                 '    global _LAST\n    r = _inner_evaluate(today=today, cache_dir=cache_dir)\n'
                 '    if r.state == "undeterminable" and _LAST is not None:\n        return _LAST\n'
                 '    _LAST = r\n    return r\n')
    elif kind == "lru":
        text = text.replace("def _inner_evaluate(", "@lru_cache(maxsize=None)\ndef _inner_evaluate(")
        text = text.replace("import pandas as pd\n", "import pandas as pd\nfrom functools import lru_cache\n", 1)
        text += ('\n\ndef evaluate_freshness_fact(*, today, cache_dir):\n'
                 '    return _inner_evaluate(today=today, cache_dir=cache_dir)\n')
    else:
        raise AssertionError(kind)
    return text


def _exec_module(monkeypatch, text: str, name: str):
    mod = types.ModuleType(name)
    mod.__file__ = "<mutant>"
    monkeypatch.setitem(sys.modules, name, mod)
    exec(compile(text, "<mutant>", "exec"), mod.__dict__)        # noqa: S102 — 僅測試內突變版
    return mod


def _recall_results(mod, root: pathlib.Path) -> list:
    """同一個 cache_dir 連續呼叫、期間改檔：回每一步的 (state, reason, data_month, upstream_state)。"""
    d = _build(root / "r")
    out = []

    def _step(today=_TODAY):
        f = mod.evaluate_freshness_fact(today=today, cache_dir=d)
        out.append((f.state, f.reason, f.data_month, f.upstream_state))
    _step()                                                            # 1 in_rule 2026-09
    _step("2026-12-05")                                                # 2 同目錄換今天 → stale
    _build(root / "r", dates=("2026-05-01", "2026-06-01", "2026-07-01"),
           meta=dict(_META, fetch_outcome="UNDETERMINED"))
    _step()                                                            # 3 改檔 → stale 2026-07、上游 UNDETERMINED
    _build(root / "r", sources=[_CBC, _CBC, ""])
    _step()                                                            # 4 來源空白 → undeterminable
    return out


_EXPECTED_RECALL = [
    ("in_rule", "in_rule", "2026-09", "NO_NEW_DATA"),
    ("stale", "stale", "2026-09", "NO_NEW_DATA"),
    ("stale", "stale", "2026-07", "UNDETERMINED"),
    ("undeterminable", "source_blank", None, "NO_NEW_DATA"),
]


def test_real_service_recomputes_after_every_change(tmp_path):
    assert _recall_results(S, tmp_path) == _EXPECTED_RECALL


@pytest.mark.parametrize("kind", ["memo", "last_state", "lru"])
def test_stateful_mutants_are_killed_by_recall_test_and_ast_guard(tmp_path, monkeypatch, kind):
    text = _mutant_text(kind)
    mod = _exec_module(monkeypatch, text, f"mutant_{kind}_m1b_m2_freshness")
    assert _recall_results(mod, tmp_path) != _EXPECTED_RECALL, "重算測試殺不死此突變"
    assert _global_state_violations(text) != [], "AST 守衛放過此突變"


def test_unmutated_text_through_same_harness_matches_real_service(tmp_path, monkeypatch):
    # 負控：同一套 exec 載入、不套突變 → 結果與預期一致（證明紅燈來自突變而非載入方式）
    mod = _exec_module(monkeypatch, _SRC, "unmutated_m1b_m2_freshness")
    assert _recall_results(mod, tmp_path) == _EXPECTED_RECALL


@pytest.mark.parametrize("snippet", [
    "_CACHE = {}\n",
    "_SEEN = []\n",
    "_S = set()\n",
    "def f(x=[]):\n    return x\n",
    "def f():\n    global _G\n    _G = 1\n",
    "def f():\n    _REASON_STATE['x'] = 'y'\n",
    "def f():\n    _REASON_STATE.update({})\n",
    "@functools.cache\ndef f():\n    return 1\n",
    "x = open('f')\n",
])
def test_global_state_guard_has_teeth_on_snippets(snippet):
    assert _global_state_violations(_SRC + "\n" + snippet) != []
